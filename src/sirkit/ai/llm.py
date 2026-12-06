"""
LLM interface with mock and llama.cpp server implementations.
"""
from __future__ import annotations

import asyncio
import json
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import AsyncIterator, Optional

import httpx

from loguru import logger

from sirkit.config import get_config


@dataclass
class LLMMessage:
    """Chat message."""
    role: str  # system, user, assistant
    content: str


@dataclass
class LLMResponse:
    """LLM response."""
    content: str
    model: str
    usage: dict | None = None
    finish_reason: str = "stop"


class LLMClient(ABC):
    """Abstract base class for LLM clients."""

    @abstractmethod
    async def chat(self, messages: list[LLMMessage], stream: bool = False,
                   temperature: float = 0.7, max_tokens: int = 512) -> LLMResponse | AsyncIterator[str]:
        """Send chat completion request."""

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if LLM service is available."""

    @abstractmethod
    async def close(self) -> None:
        """Close connections."""


class MockLLMClient(LLMClient):
    """Mock LLM for testing the voice pipeline."""

    def __init__(self):
        self._responses = [
            "Hello! How can I help you today?",
            "That's an interesting question. Let me think about it.",
            "I'm doing well, thank you for asking!",
            "I understand. Is there anything specific you'd like me to do?",
            "That sounds like a plan. Let me know if you need anything else.",
            "I'm just a mock LLM for testing the voice pipeline.",
            "The voice pipeline is working correctly!",
        ]
        self._index = 0

    async def chat(self, messages: list[LLMMessage], stream: bool = False,
                   temperature: float = 0.7, max_tokens: int = 512) -> LLMResponse | AsyncIterator[str]:
        # Get last user message
        user_msg = next((m.content for m in reversed(messages) if m.role == "user"), "")

        # Simulate processing delay
        await asyncio.sleep(0.2)

        response = self._responses[self._index % len(self._responses)]
        self._index += 1

        if stream:
            async def stream_gen():
                words = response.split()
                for word in words:
                    yield word + " "
                    await asyncio.sleep(0.03)
            return stream_gen()

        return LLMResponse(
            content=response,
            model="mock-llm",
            usage={"prompt_tokens": 10, "completion_tokens": len(response.split())},
        )

    async def health_check(self) -> bool:
        return True

    async def close(self) -> None:
        pass


class LlamaCppServerClient(LLMClient):
    """
    Client for llama.cpp server (OpenAI-compatible API).
    """

    def __init__(self, base_url: str = "http://127.0.0.1:8080/v1",
                 api_key: str = "sk-local", timeout: float = 120.0):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self._client: Optional[httpx.AsyncClient] = None
        self._timeout = timeout

    async def _ensure_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=self._timeout,
            )
        return self._client

    async def chat(self, messages: list[LLMMessage], stream: bool = False,
                   temperature: float = 0.7, max_tokens: int = 512) -> LLMResponse | AsyncIterator[str]:
        client = await self._ensure_client()

        payload = {
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": stream,
        }

        if stream:
            async def stream_gen():
                async with client.stream("POST", "/chat/completions", json=payload) as response:
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if line.startswith("data: "):
                            data = line[6:]
                            if data == "[DONE]":
                                break
                            try:
                                chunk = json.loads(data)
                                delta = chunk.get("choices", [{}])[0].get("delta", {})
                                content = delta.get("content", "")
                                if content:
                                    yield content
                            except json.JSONDecodeError:
                                continue
            return stream_gen()
        else:
            response = await client.post("/chat/completions", json=payload)
            response.raise_for_status()
            data = response.json()
            choice = data["choices"][0]
            return LLMResponse(
                content=choice["message"]["content"],
                model=data.get("model", "unknown"),
                usage=data.get("usage"),
                finish_reason=choice.get("finish_reason", "stop"),
            )

    async def health_check(self) -> bool:
        try:
            client = await self._ensure_client()
            response = await client.get("/health")
            return response.status_code == 200
        except Exception:
            return False

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None


class LLMManager:
    """
    Manages LLM client with fallback support.
    """

    def __init__(self, use_mock: bool = True):
        self.use_mock = use_mock
        self._client: Optional[LLMClient] = None
        self._primary: Optional[LLMClient] = None
        self._fallback: Optional[LLMClient] = None

    async def initialize(self) -> None:
        """Initialize LLM clients based on config."""
        cfg = get_config()

        if self.use_mock:
            self._primary = MockLLMClient()
            self._client = self._primary
            logger.info("LLM Manager initialized with Mock LLM")
        else:
            # Primary: llama.cpp server
            self._primary = LlamaCppServerClient(base_url=cfg.llm.server_url)
            # Fallback: could be another server or mock
            self._fallback = MockLLMClient()
            self._client = self._primary
            logger.info(f"LLM Manager initialized with llama.cpp server: {cfg.llm.server_url}")

    async def chat(self, messages: list[LLMMessage], **kwargs) -> LLMResponse | AsyncIterator[str]:
        """Chat with primary, fallback on failure."""
        if self._client is None:
            raise RuntimeError("LLM not initialized. Call initialize() first.")

        try:
            return await self._client.chat(messages, **kwargs)
        except Exception as e:
            logger.warning(f"Primary LLM failed: {e}. Trying fallback...")
            if self._fallback and self._client is self._primary:
                self._client = self._fallback
                return await self._fallback.chat(messages, **kwargs)
            raise

    async def health_check(self) -> bool:
        if self._primary:
            return await self._primary.health_check()
        return False

    async def close(self) -> None:
        if self._primary:
            await self._primary.close()
        if self._fallback:
            await self._fallback.close()

    def set_mock_mode(self, enabled: bool) -> None:
        """Switch between mock and real LLM."""
        if enabled and not self.use_mock:
            self.use_mock = True
            self._client = self._fallback or MockLLMClient()
            logger.info("Switched to MOCK LLM mode")
        elif not enabled and self.use_mock:
            self.use_mock = False
            self._client = self._primary
            logger.info("Switched to REAL LLM mode")