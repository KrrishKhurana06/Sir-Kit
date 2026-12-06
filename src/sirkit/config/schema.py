"""
Pydantic schema for Sir-Kit configuration.
"""
from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class AudioConfig(BaseModel):
    sample_rate_in: int = Field(default=48000, ge=8000, le=96000)
    sample_rate_vad: int = Field(default=16000, ge=8000, le=48000)
    sample_rate_tts: int = Field(default=22050, ge=8000, le=48000)
    block_size: int = Field(default=480, ge=64, le=4096)
    input_device: int | None = None
    output_device: int | None = None


class VADConfig(BaseModel):
    threshold: float = Field(default=0.5, ge=0.0, le=1.0)
    min_speech_ms: int = Field(default=250, ge=50)
    min_silence_ms: int = Field(default=100, ge=50)


class WakeWordConfig(BaseModel):
    model: str = "hey_sir_kit.onnx"
    sensitivity: float = Field(default=0.5, ge=0.0, le=1.0)
    confirmation_count: int = Field(default=2, ge=1)
    confirmation_window_s: float = Field(default=3.0, ge=0.5)
    cooldown_s: float = Field(default=2.0, ge=0.5)
    mode: Literal["wakeword", "push_to_talk"] = "push_to_talk"


class ASRConfig(BaseModel):
    model: str = "small.en"
    device: Literal["cuda", "cpu"] = "cuda"
    compute_type: Literal["int8", "int8_float16", "float16", "float32"] = "int8_float16"
    beam_size: int = Field(default=5, ge=1, le=10)
    vad_filter: bool = True
    download_root: str = "D:/Sir-Kit/models/asr"


class TTSConfig(BaseModel):
    model: str = "en_US-lessac-medium.onnx"
    length_scale: float = Field(default=1.0, ge=0.5, le=2.0)
    stream_chunk_chars: int = Field(default=120, ge=50)
    download_root: str = "D:/Sir-Kit/models/tts"


class LLMPrimaryConfig(BaseModel):
    model: str = "qwen2.5-3b-instruct-q4_k_m.gguf"
    n_gpu_layers: int = Field(default=999, ge=0)
    n_ctx: int = Field(default=8192, ge=512)
    n_batch: int = Field(default=512, ge=1)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    top_p: float = Field(default=0.95, ge=0.0, le=1.0)


class LLMFallbackConfig(BaseModel):
    model: str = "phi-3.5-mini-instruct-q4_k_m.gguf"
    n_gpu_layers: int = Field(default=999, ge=0)


class LLMConfig(BaseModel):
    primary: LLMPrimaryConfig = Field(default_factory=LLMPrimaryConfig)
    fallback: LLMFallbackConfig = Field(default_factory=LLMFallbackConfig)
    server_url: str = "http://127.0.0.1:8080/v1"


class MemoryConfig(BaseModel):
    chroma_persist_dir: str = "D:/Sir-Kit/data/memory/chromadb"
    collection: str = "conversations"
    episodic_retention_days: int = 365


class WindowsConfig(BaseModel):
    approval_required: list[str] = Field(default_factory=lambda: [
        "file_delete", "send_message", "install_software",
        "system_setting", "browser_submit", "youtube_publish"
    ])


class SecurityConfig(BaseModel):
    audit_log: str = "D:/Sir-Kit/data/logs/audit.sqlite3"
    encrypt_secrets: bool = True


class AppConfig(BaseModel):
    name: str = "Sir-Kit"
    version: str = "0.1.0"
    data_dir: str = "D:/Sir-Kit/data"
    models_dir: str = "D:/Sir-Kit/models"
    cache_dir: str = "E:/Sir-Kit/cache"

    audio: AudioConfig = Field(default_factory=AudioConfig)
    voice: "VoiceConfig" = Field(default_factory=lambda: VoiceConfig())
    llm: LLMConfig = Field(default_factory=LLMConfig)
    memory: MemoryConfig = Field(default_factory=MemoryConfig)
    windows: WindowsConfig = Field(default_factory=WindowsConfig)
    security: SecurityConfig = Field(default_factory=SecurityConfig)

    @field_validator("data_dir", "models_dir", "cache_dir", mode="before")
    @classmethod
    def expand_path(cls, v: str) -> str:
        return str(Path(v).expanduser().resolve())


class VoiceConfig(BaseModel):
    vad: VADConfig = Field(default_factory=VADConfig)
    wakeword: WakeWordConfig = Field(default_factory=WakeWordConfig)
    asr: ASRConfig = Field(default_factory=ASRConfig)
    tts: TTSConfig = Field(default_factory=TTSConfig)


# Resolve forward reference
AppConfig.model_rebuild()