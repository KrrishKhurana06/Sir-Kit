"""
Wake word detection module with modular interface.

Supports:
- Push-to-talk mode (for testing without wake word model)
- openWakeWord ONNX models (when custom model is ready)
"""
from __future__ import annotations

import asyncio
import numpy as np
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from loguru import logger

from sirkit.config import get_config
from sirkit.core import event_bus


class WakeWordMode(Enum):
    PUSH_TO_TALK = "push_to_talk"
    WAKEWORD = "wakeword"


@dataclass
class WakeWordResult:
    """Result of wake word detection."""
    detected: bool
    confidence: float
    model_name: str
    timestamp: float


class WakeWordDetector(ABC):
    """Abstract base class for wake word detectors."""

    @abstractmethod
    async def start(self) -> None:
        """Start the detector."""

    @abstractmethod
    async def stop(self) -> None:
        """Stop the detector."""

    @abstractmethod
    async def process(self, audio: np.ndarray) -> Optional[WakeWordResult]:
        """Process audio chunk and return detection result if any."""

    @abstractmethod
    def reset(self) -> None:
        """Reset detector state."""


class PushToTalkDetector(WakeWordDetector):
    """
    Push-to-talk detector for testing.
    Activates on external trigger (hotkey) rather than wake word.
    """

    def __init__(self):
        self._active = False
        self._trigger_event = asyncio.Event()

    async def start(self) -> None:
        logger.info("Push-to-talk detector started (waiting for trigger)")

    async def stop(self) -> None:
        logger.info("Push-to-talk detector stopped")

    def trigger(self) -> None:
        """External trigger (e.g., from hotkey handler)."""
        self._trigger_event.set()

    async def process(self, audio: np.ndarray) -> Optional[WakeWordResult]:
        # Wait for trigger with timeout
        try:
            await asyncio.wait_for(self._trigger_event.wait(), timeout=0.01)
            self._trigger_event.clear()
            return WakeWordResult(
                detected=True,
                confidence=1.0,
                model_name="push_to_talk",
                timestamp=asyncio.get_event_loop().time()
            )
        except asyncio.TimeoutError:
            return None

    def reset(self) -> None:
        self._trigger_event.clear()


class OpenWakeWordDetector(WakeWordDetector):
    """
    openWakeWord detector using ONNX models.
    """

    def __init__(self, model_path: str, sensitivity: float = 0.5,
                 confirmation_count: int = 2, confirmation_window_s: float = 3.0,
                 cooldown_s: float = 2.0):
        self.model_path = model_path
        self.sensitivity = sensitivity
        self.confirmation_count = confirmation_count
        self.confirmation_window_s = confirmation_window_s
        self.cooldown_s = cooldown_s

        self._model = None
        self._recent_detections: list[float] = []
        self._last_detection_time = 0.0
        self._cooldown_until = 0.0

    async def start(self) -> None:
        import openwakeword
        self._model = openwakeword.Model(
            wakeword_models=[self.model_path],
            inference_framework="onnx"
        )
        logger.info(f"openWakeWord detector started: {self.model_path}")

    async def stop(self) -> None:
        logger.info("openWakeWord detector stopped")

    async def process(self, audio: np.ndarray) -> Optional[WakeWordResult]:
        if self._model is None:
            return None

        # Check cooldown
        now = asyncio.get_event_loop().time()
        if now < self._cooldown_until:
            return None

        # openWakeWord expects 16kHz, 1280 samples (80ms)
        # Process in 1280-sample chunks
        results = []
        for i in range(0, len(audio), 1280):
            chunk = audio[i:i+1280]
            if len(chunk) < 1280:
                # Pad with zeros
                chunk = np.pad(chunk, (0, 1280 - len(chunk)), mode='constant')

            predictions = self._model.predict(chunk)
            for model_name, score in predictions.items():
                if score >= self.sensitivity:
                    results.append((model_name, float(score)))

        if not results:
            return None

        # Take highest confidence detection
        model_name, confidence = max(results, key=lambda x: x[1])
        now = asyncio.get_event_loop().time()

        # Confirmation logic
        self._recent_detections = [t for t in self._recent_detections if now - t < self.confirmation_window_s]
        self._recent_detections.append(now)

        if len(self._recent_detections) >= self.confirmation_count:
            # Confirmed detection!
            self._recent_detections.clear()
            self._cooldown_until = now + self.cooldown_s

            return WakeWordResult(
                detected=True,
                confidence=confidence,
                model_name=model_name,
                timestamp=now
            )

        return None

    def reset(self) -> None:
        self._recent_detections.clear()
        self._cooldown_until = 0.0


class WakeWordManager:
    """
    Manages wake word detection with support for multiple modes.
    """

    def __init__(self):
        self._detector: Optional[WakeWordDetector] = None
        self._mode = WakeWordMode.PUSH_TO_TALK
        self._push_to_talk_detector = PushToTalkDetector()
        self._oww_detector: Optional[OpenWakeWordDetector] = None

    async def initialize(self) -> None:
        """Initialize based on config."""
        cfg = get_config()
        self._mode = WakeWordMode(cfg.voice.wakeword.mode)

        if self._mode == WakeWordMode.PUSH_TO_TALK:
            self._detector = self._push_to_talk_detector
            await self._detector.start()
            logger.info("Wake word manager initialized in PUSH_TO_TALK mode")
        else:
            # Try to load openWakeWord model
            model_path = f"D:/Sir-Kit/models/wakeword/{cfg.voice.wakeword.model}"
            import os
            if os.path.exists(model_path):
                self._oww_detector = OpenWakeWordDetector(
                    model_path=model_path,
                    sensitivity=cfg.voice.wakeword.sensitivity,
                    confirmation_count=cfg.voice.wakeword.confirmation_count,
                    confirmation_window_s=cfg.voice.wakeword.confirmation_window_s,
                    cooldown_s=cfg.voice.wakeword.cooldown_s,
                )
                await self._oww_detector.start()
                self._detector = self._oww_detector
                logger.info(f"Wake word manager initialized in WAKEWORD mode: {model_path}")
            else:
                logger.warning(f"Wake word model not found at {model_path}, falling back to PUSH_TO_TALK")
                self._mode = WakeWordMode.PUSH_TO_TALK
                self._detector = self._push_to_talk_detector
                await self._detector.start()

    async def shutdown(self) -> None:
        if self._detector:
            await self._detector.stop()
        self._detector = None

    def trigger_push_to_talk(self) -> None:
        """Trigger push-to-talk (call from hotkey handler)."""
        if self._mode == WakeWordMode.PUSH_TO_TALK:
            self._push_to_talk_detector.trigger()

    async def process(self, audio: np.ndarray) -> Optional[WakeWordResult]:
        if self._detector:
            return await self._detector.process(audio)
        return None

    def reset(self) -> None:
        if self._detector:
            self._detector.reset()

    @property
    def mode(self) -> WakeWordMode:
        return self._mode

    @property
    def is_push_to_talk(self) -> bool:
        return self._mode == WakeWordMode.PUSH_TO_TALK