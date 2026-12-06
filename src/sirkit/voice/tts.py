"""
Text-to-Speech using Piper (ONNX Runtime).
"""
from __future__ import annotations

import asyncio
import numpy as np
from dataclasses import dataclass
from pathlib import Path
from typing import AsyncIterator, Optional

from piper_tts.voice import PiperVoice
from piper_tts.config import SynthesisConfig

from loguru import logger

from sirkit.config import get_config


@dataclass
class TTSResult:
    """Result of TTS synthesis."""
    audio: np.ndarray
    sample_rate: int
    duration: float
    text: str


class PiperTTS:
    """
    Wrapper for Piper TTS with streaming support.
    """

    def __init__(self, model_path: str, length_scale: float = 1.0,
                 stream_chunk_chars: int = 120):
        self.model_path = Path(model_path)
        self.length_scale = length_scale
        self.stream_chunk_chars = stream_chunk_chars

        self._voice: Optional[PiperVoice] = None
        self._loaded = False

    async def load(self) -> None:
        """Load the Piper voice model."""
        if not self.model_path.exists():
            raise FileNotFoundError(f"Piper model not found: {self.model_path}")

        loop = asyncio.get_event_loop()
        self._voice = await loop.run_in_executor(
            None,
            lambda: PiperVoice.load(str(self.model_path))
        )
        self._loaded = True
        logger.info(f"Piper TTS loaded: {self.model_path} (sample_rate={self._voice.config.sample_rate})")

    def unload(self) -> None:
        """Unload the model."""
        self._voice = None
        self._loaded = False
        logger.info("Piper TTS unloaded")

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    @property
    def sample_rate(self) -> int:
        return self._voice.config.sample_rate if self._voice else 22050

    async def synthesize(self, text: str) -> TTSResult:
        """
        Synthesize text to audio (non-streaming).

        Args:
            text: Text to synthesize

        Returns:
            TTSResult with complete audio
        """
        if not self._loaded or self._voice is None:
            raise RuntimeError("TTS model not loaded. Call load() first.")

        # Create synthesis config with length_scale
        syn_config = SynthesisConfig(length_scale=self.length_scale)

        loop = asyncio.get_event_loop()
        audio_chunks = await loop.run_in_executor(
            None,
            lambda: list(self._voice.synthesize(text, syn_config=syn_config))
        )

        if not audio_chunks:
            return TTSResult(
                audio=np.array([], dtype=np.int16),
                sample_rate=self.sample_rate,
                duration=0.0,
                text=text,
            )

        audio = np.concatenate(audio_chunks)
        return TTSResult(
            audio=audio,
            sample_rate=self.sample_rate,
            duration=len(audio) / self.sample_rate,
            text=text,
        )

    async def synthesize_streaming(self, text: str) -> AsyncIterator[np.ndarray]:
        """
        Stream audio chunks as they're generated.

        Yields:
            Audio chunks (int16 arrays) as they're generated
        """
        if not self._loaded or self._voice is None:
            raise RuntimeError("TTS model not loaded. Call load() first.")

        # Create synthesis config
        syn_config = SynthesisConfig(length_scale=self.length_scale)

        # Piper's synthesize is already a generator, but we run in executor
        loop = asyncio.get_event_loop()
        queue: asyncio.Queue = asyncio.Queue()

        def producer():
            try:
                for chunk in self._voice.synthesize(text, syn_config=syn_config):
                    queue.put_nowait(chunk)
            except Exception as e:
                queue.put_nowait(e)
            finally:
                queue.put_nowait(None)  # Sentinel

        # Run producer in executor
        asyncio.create_task(loop.run_in_executor(None, producer))

        while True:
            chunk = await queue.get()
            if chunk is None:
                break
            if isinstance(chunk, Exception):
                raise chunk
            yield chunk

    async def speak(self, text: str, playback) -> None:
        """
        Synthesize and play text directly.

        Args:
            text: Text to speak
            playback: AudioPlayback instance
        """
        async for chunk in self.synthesize_streaming(text):
            await playback.write(chunk)


class MockTTS:
    """Mock TTS for testing."""

    def __init__(self, sample_rate: int = 22050):
        self.sample_rate = sample_rate
        self._loaded = True

    async def load(self) -> None:
        logger.info("Mock TTS loaded")

    def unload(self) -> None:
        pass

    @property
    def is_loaded(self) -> bool:
        return True

    async def synthesize(self, text: str) -> TTSResult:
        await asyncio.sleep(0.05)  # Simulate generation
        # Generate a simple tone
        duration = 0.5
        t = np.linspace(0, duration, int(self.sample_rate * duration), dtype=np.float32)
        audio_float = 0.3 * np.sin(2 * np.pi * 440 * t)
        audio = (audio_float * 32767).astype(np.int16)
        return TTSResult(
            audio=audio,
            sample_rate=self.sample_rate,
            duration=duration,
            text=text,
        )

    async def synthesize_streaming(self, text: str) -> AsyncIterator[np.ndarray]:
        result = await self.synthesize(text)
        # Yield in chunks
        chunk_size = self.sample_rate // 10  # 100ms chunks
        for i in range(0, len(result.audio), chunk_size):
            yield result.audio[i:i+chunk_size]
            await asyncio.sleep(0.01)

    async def speak(self, text: str, playback) -> None:
        async for chunk in self.synthesize_streaming(text):
            await playback.write(chunk)


async def create_tts(use_mock: bool = False) -> PiperTTS | MockTTS:
    """Factory to create TTS from config."""
    if use_mock:
        tts = MockTTS()
        await tts.load()
        return tts

    cfg = get_config()
    model_path = Path(cfg.models_dir) / "tts" / cfg.voice.tts.model

    tts = PiperTTS(
        model_path=str(model_path),
        length_scale=cfg.voice.tts.length_scale,
        stream_chunk_chars=cfg.voice.tts.stream_chunk_chars,
    )
    await tts.load()
    return tts