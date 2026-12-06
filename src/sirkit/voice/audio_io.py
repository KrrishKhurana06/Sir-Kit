"""
Audio I/O module for microphone capture and speaker playback.
"""
from __future__ import annotations

import asyncio
import numpy as np
import sounddevice as sd
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import AsyncIterator, Optional

from loguru import logger

from sirkit.config import get_config


@dataclass
class AudioConfig:
    sample_rate: int
    channels: int
    dtype: str
    block_size: int
    device: Optional[int]


class AudioCapture:
    """Async microphone audio capture with automatic resampling."""

    def __init__(self, target_sr: int = 16000):
        self.target_sr = target_sr
        self._stream: Optional[sd.InputStream] = None
        self._queue: asyncio.Queue = asyncio.Queue(maxsize=50)
        self._running = False
        self._resample_buffer = np.array([], dtype=np.float32)

    def _callback(self, indata: np.ndarray, frames: int, time_info, status):
        """Sounddevice callback (runs in audio thread)."""
        if status:
            logger.warning(f"Audio input status: {status}")
        # Convert to float32 mono
        audio = indata[:, 0].astype(np.float32) / 32768.0
        try:
            self._queue.put_nowait(audio)
        except asyncio.QueueFull:
            logger.warning("Audio queue full, dropping frame")

    async def start(self, config: AudioConfig) -> None:
        """Start audio capture."""
        self._stream = sd.InputStream(
            samplerate=config.sample_rate,
            channels=config.channels,
            dtype=config.dtype,
            blocksize=config.block_size,
            device=config.device,
            callback=self._callback,
        )
        self._stream.start()
        self._running = True
        logger.info(f"Audio capture started: {config.sample_rate}Hz -> {self.target_sr}Hz")

    async def stop(self) -> None:
        """Stop audio capture."""
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        self._running = False
        logger.info("Audio capture stopped")

    async def read_resampled(self, chunk_samples: int) -> np.ndarray:
        """Read and resample audio to target sample rate."""
        ratio = self._stream.samplerate / self.target_sr if self._stream else 3.0

        while len(self._resample_buffer) < chunk_samples:
            chunk = await self._queue.get()
            self._resample_buffer = np.concatenate([self._resample_buffer, chunk])

        # Simple linear interpolation resampling
        output = np.zeros(chunk_samples, dtype=np.float32)
        for i in range(chunk_samples):
            src_idx = i * ratio
            idx = int(src_idx)
            frac = src_idx - idx
            if idx + 1 < len(self._resample_buffer):
                output[i] = self._resample_buffer[idx] * (1 - frac) + self._resample_buffer[idx + 1] * frac
            elif idx < len(self._resample_buffer):
                output[i] = self._resample_buffer[idx]
            else:
                output[i] = 0.0

        self._resample_buffer = self._resample_buffer[int(chunk_samples * ratio):]
        return output

    @property
    def is_running(self) -> bool:
        return self._running


class AudioPlayback:
    """Async audio playback for TTS output."""

    def __init__(self):
        self._stream: Optional[sd.OutputStream] = None
        self._running = False

    async def start(self, config: AudioConfig) -> None:
        """Start audio playback stream."""
        self._stream = sd.OutputStream(
            samplerate=config.sample_rate,
            channels=config.channels,
            dtype=config.dtype,
            blocksize=config.block_size,
            device=config.device,
        )
        self._stream.start()
        self._running = True
        logger.info(f"Audio playback started: {config.sample_rate}Hz")

    async def stop(self) -> None:
        """Stop audio playback."""
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        self._running = False
        logger.info("Audio playback stopped")

    async def write(self, audio: np.ndarray) -> None:
        """Write audio to playback stream (blocking until written)."""
        if not self._stream or not self._running:
            return
        # Convert float32 [-1,1] to int16
        int_audio = (audio * 32767).astype(np.int16)
        await asyncio.get_event_loop().run_in_executor(None, self._stream.write, int_audio)

    @property
    def is_running(self) -> bool:
        return self._running


@asynccontextmanager
async def audio_session():
    """Context manager for full audio session (capture + playback)."""
    cfg = get_config()
    capture = AudioCapture(target_sr=cfg.audio.sample_rate_vad)
    playback = AudioPlayback()

    capture_cfg = AudioConfig(
        sample_rate=cfg.audio.sample_rate_in,
        channels=1,
        dtype="int16",
        block_size=cfg.audio.block_size,
        device=cfg.audio.input_device,
    )
    playback_cfg = AudioConfig(
        sample_rate=cfg.audio.sample_rate_tts,
        channels=1,
        dtype="int16",
        block_size=cfg.audio.block_size,
        device=cfg.audio.output_device,
    )

    await capture.start(capture_cfg)
    await playback.start(playback_cfg)

    try:
        yield capture, playback
    finally:
        await capture.stop()
        await playback.stop()


def list_audio_devices() -> list[dict]:
    """List available audio devices."""
    devices = sd.query_devices()
    return [
        {
            "index": i,
            "name": d["name"],
            "input_channels": d["max_input_channels"],
            "output_channels": d["max_output_channels"],
            "default_samplerate": d["default_samplerate"],
        }
        for i, d in enumerate(devices)
    ]