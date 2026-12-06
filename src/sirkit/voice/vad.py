"""
Voice Activity Detection using Silero VAD (ONNX Runtime).
"""
from __future__ import annotations

import asyncio
import numpy as np
import onnxruntime as ort
from dataclasses import dataclass
from typing import Optional

from loguru import logger

from sirkit.config import get_config


@dataclass
class VADResult:
    """Result of VAD processing."""
    speech_prob: float
    is_speech: bool
    timestamp: float


class SileroVAD:
    """
    Silero VAD v5 wrapper using ONNX Runtime.
    Processes 16kHz mono audio in 512-sample (32ms) chunks.
    """

    SAMPLE_RATE = 16000
    CHUNK_SIZE = 512  # 32ms at 16kHz

    def __init__(self, threshold: float = 0.5, min_speech_ms: int = 250, min_silence_ms: int = 100):
        self.threshold = threshold
        self.min_speech_samples = int(min_speech_ms * self.SAMPLE_RATE / 1000)
        self.min_silence_samples = int(min_silence_ms * self.SAMPLE_RATE / 1000)

        self._session: Optional[ort.InferenceSession] = None
        self._h = np.zeros((2, 1, 64), dtype=np.float32)  # LSTM hidden state (batch=2, seq=1, hidden=64)
        self._c = np.zeros((2, 1, 64), dtype=np.float32)  # LSTM cell state (batch=2, seq=1, hidden=64)
        self._context = np.array([], dtype=np.float32)
        self._speech_frames = 0
        self._silence_frames = 0
        self._in_speech = False

    async def load(self, model_path: Optional[str] = None) -> None:
        """Load the ONNX model."""
        if model_path is None:
            # Use the Silero VAD model bundled with openWakeWord or download
            import openwakeword
            model_path = openwakeword.VAD_MODELS['silero_vad']['model_path']

        self._session = ort.InferenceSession(
            model_path,
            providers=['CPUExecutionProvider'],  # VAD runs fast on CPU
            sess_options=ort.SessionOptions()
        )
        logger.info(f"Silero VAD loaded from {model_path}")

    def reset(self) -> None:
        """Reset internal state."""
        self._h = np.zeros((2, 1, 64), dtype=np.float32)  # LSTM hidden state (batch=2, seq=1, hidden=64)
        self._c = np.zeros((2, 1, 64), dtype=np.float32)  # LSTM cell state (batch=2, seq=1, hidden=64)
        self._context = np.array([], dtype=np.float32)
        self._speech_frames = 0
        self._silence_frames = 0
        self._in_speech = False

    def process(self, audio: np.ndarray) -> VADResult:
        """
        Process audio chunk and return speech probability.

        Args:
            audio: Float32 mono audio at 16kHz, any length (will be chunked)

        Returns:
            VADResult with speech probability and binary decision
        """
        if self._session is None:
            raise RuntimeError("VAD not loaded. Call load() first.")

        # Accumulate audio into 512-sample chunks
        self._context = np.concatenate([self._context, audio])
        results = []

        while len(self._context) >= self.CHUNK_SIZE:
            chunk = self._context[:self.CHUNK_SIZE]
            self._context = self._context[self.CHUNK_SIZE:]

            # Prepare input: [1, 512]
            input_tensor = chunk.reshape(1, -1).astype(np.float32)

            # Run inference
            outputs = self._session.run(
                None,
                {
                    "input": input_tensor,
                    "h": self._h,
                    "c": self._c,
                    "sr": np.array([self.SAMPLE_RATE], dtype=np.int64),
                }
            )

            speech_prob = float(outputs[0][0, 0])
            self._h = outputs[1]  # Updated hidden state
            self._c = outputs[2]  # Updated cell state

            # Hysteresis for stable detection
            is_speech = speech_prob > self.threshold

            if is_speech:
                self._speech_frames += 1
                self._silence_frames = 0
            else:
                self._silence_frames += 1
                self._speech_frames = 0

            # State transitions with minimum duration
            if not self._in_speech and self._speech_frames * self.CHUNK_SIZE >= self.min_speech_samples:
                self._in_speech = True
            elif self._in_speech and self._silence_frames * self.CHUNK_SIZE >= self.min_silence_samples:
                self._in_speech = False

            results.append(VADResult(
                speech_prob=speech_prob,
                is_speech=self._in_speech,
                timestamp=asyncio.get_event_loop().time()
            ))

        # Return latest result or default
        return results[-1] if results else VADResult(0.0, False, asyncio.get_event_loop().time())


class StreamingVAD:
    """
    High-level streaming VAD that emits speech segments.
    """

    def __init__(self, vad: SileroVAD):
        self.vad = vad
        self._segment_buffer = np.array([], dtype=np.float32)
        self._in_segment = False
        self._segment_start = 0.0

    def process(self, audio: np.ndarray) -> list[np.ndarray]:
        """
        Process audio and return completed speech segments.

        Args:
            audio: Float32 mono audio at 16kHz

        Returns:
            List of completed speech segments (each is a float32 array)
        """
        result = self.vad.process(audio)
        completed = []

        if result.is_speech and not self._in_segment:
            # Speech started
            self._in_segment = True
            self._segment_start = result.timestamp
            self._segment_buffer = audio.copy()

        elif result.is_speech and self._in_segment:
            # Continue speech
            self._segment_buffer = np.concatenate([self._segment_buffer, audio])

        elif not result.is_speech and self._in_segment:
            # Speech ended
            self._in_segment = False
            completed.append(self._segment_buffer)
            self._segment_buffer = np.array([], dtype=np.float32)

        return completed

    def flush(self) -> list[np.ndarray]:
        """Flush any remaining segment."""
        if self._in_segment and len(self._segment_buffer) > 0:
            self._in_segment = False
            segment = self._segment_buffer
            self._segment_buffer = np.array([], dtype=np.float32)
            return [segment]
        return []


async def create_vad() -> SileroVAD:
    """Factory to create and load VAD from config."""
    cfg = get_config()
    vad = SileroVAD(
        threshold=cfg.voice.vad.threshold,
        min_speech_ms=cfg.voice.vad.min_speech_ms,
        min_silence_ms=cfg.voice.vad.min_silence_ms,
    )
    await vad.load()
    return vad