"""
Speech-to-Text using faster-whisper (CTranslate2).
"""
from __future__ import annotations

import asyncio
import numpy as np
from dataclasses import dataclass
from typing import Optional

from faster_whisper import WhisperModel

from loguru import logger

from sirkit.config import get_config


@dataclass
class TranscriptionResult:
    """Result of speech transcription."""
    text: str
    language: str
    language_probability: float
    duration: float
    segments: list[dict]


class WhisperASR:
    """
    Wrapper for faster-whisper with streaming support.
    """

    def __init__(self, model_name: str = "small.en", device: str = "cuda",
                 compute_type: str = "int8_float16", beam_size: int = 5,
                 vad_filter: bool = True, download_root: str = "D:/Sir-Kit/models/asr"):
        self.model_name = model_name
        self.device = device
        self.compute_type = compute_type
        self.beam_size = beam_size
        self.vad_filter = vad_filter
        self.download_root = download_root

        self._model: Optional[WhisperModel] = None
        self._loaded = False

    async def load(self) -> None:
        """Load the Whisper model."""
        loop = asyncio.get_event_loop()
        self._model = await loop.run_in_executor(
            None,
            lambda: WhisperModel(
                self.model_name,
                device=self.device,
                compute_type=self.compute_type,
                download_root=self.download_root,
            )
        )
        self._loaded = True
        logger.info(f"faster-whisper loaded: {self.model_name} on {self.device} ({self.compute_type})")

    def unload(self) -> None:
        """Unload the model to free memory."""
        self._model = None
        self._loaded = False
        logger.info("faster-whisper unloaded")

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    async def transcribe(self, audio: np.ndarray, language: str = "en") -> TranscriptionResult:
        """
        Transcribe audio to text.

        Args:
            audio: Float32 mono audio at 16kHz
            language: Language code (default: en)

        Returns:
            TranscriptionResult with text and metadata
        """
        if not self._loaded or self._model is None:
            raise RuntimeError("ASR model not loaded. Call load() first.")

        # Ensure audio is float32
        if audio.dtype != np.float32:
            audio = audio.astype(np.float32)

        # Normalize to [-1, 1] if needed
        if audio.max() > 1.0 or audio.min() < -1.0:
            audio = audio / 32768.0

        # Run transcription in executor (blocking call)
        loop = asyncio.get_event_loop()
        segments, info = await loop.run_in_executor(
            None,
            lambda: self._model.transcribe(
                audio,
                beam_size=self.beam_size,
                language=language,
                vad_filter=self.vad_filter,
                condition_on_previous_text=False,
            )
        )

        # Collect segments
        segment_list = []
        full_text = []
        for seg in segments:
            segment_list.append({
                "start": seg.start,
                "end": seg.end,
                "text": seg.text,
                "avg_logprob": seg.avg_logprob,
                "no_speech_prob": seg.no_speech_prob,
            })
            full_text.append(seg.text)

        return TranscriptionResult(
            text=" ".join(full_text).strip(),
            language=info.language,
            language_probability=info.language_probability,
            duration=info.duration,
            segments=segment_list,
        )

    async def transcribe_streaming(self, audio_chunks: list[np.ndarray],
                                    language: str = "en") -> list[TranscriptionResult]:
        """
        Transcribe multiple chunks (for longer audio).
        """
        if not audio_chunks:
            return []

        # Concatenate chunks
        audio = np.concatenate(audio_chunks)
        return [await self.transcribe(audio, language)]


class MockASR:
    """Mock ASR for testing without model."""

    def __init__(self):
        self._responses = [
            "Hello, how can I help you?",
            "What would you like me to do?",
            "I heard you say something.",
            "Testing the voice pipeline.",
        ]
        self._index = 0

    async def load(self) -> None:
        logger.info("Mock ASR loaded")

    def unload(self) -> None:
        pass

    @property
    def is_loaded(self) -> bool:
        return True

    async def transcribe(self, audio: np.ndarray, language: str = "en") -> TranscriptionResult:
        # Simulate processing delay
        await asyncio.sleep(0.1)
        text = self._responses[self._index % len(self._responses)]
        self._index += 1
        return TranscriptionResult(
            text=text,
            language="en",
            language_probability=1.0,
            duration=len(audio) / 16000,
            segments=[{"start": 0, "end": len(audio)/16000, "text": text}]
        )


async def create_asr(use_mock: bool = False) -> WhisperASR | MockASR:
    """Factory to create ASR from config."""
    if use_mock:
        asr = MockASR()
        await asr.load()
        return asr

    cfg = get_config()
    asr = WhisperASR(
        model_name=cfg.voice.asr.model,
        device=cfg.voice.asr.device,
        compute_type=cfg.voice.asr.compute_type,
        beam_size=cfg.voice.asr.beam_size,
        vad_filter=cfg.voice.asr.vad_filter,
        download_root=cfg.voice.asr.download_root,
    )
    await asr.load()
    return asr