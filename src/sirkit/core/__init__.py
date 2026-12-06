"""
Core infrastructure: event bus, logging, lifecycle.
"""
from __future__ import annotations

import asyncio
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Callable, Awaitable
from contextlib import asynccontextmanager

from loguru import logger


EventCallback = Callable[[str, Any], Awaitable[None]]


@dataclass
class EventBus:
    """
    Simple async event bus for inter-component communication.
    """
    _subscribers: dict[str, list[EventCallback]] = field(default_factory=lambda: defaultdict(list))
    _history: list[tuple[str, Any]] = field(default_factory=list)
    _max_history: int = 1000

    def subscribe(self, event_type: str, callback: EventCallback) -> None:
        """Subscribe to an event type."""
        self._subscribers[event_type].append(callback)
        logger.debug(f"Subscribed to '{event_type}': {callback.__qualname__}")

    def unsubscribe(self, event_type: str, callback: EventCallback) -> None:
        """Unsubscribe from an event type."""
        if callback in self._subscribers[event_type]:
            self._subscribers[event_type].remove(callback)

    async def emit(self, event_type: str, data: Any = None) -> None:
        """Emit an event to all subscribers."""
        self._history.append((event_type, data))
        if len(self._history) > self._max_history:
            self._history.pop(0)

        for callback in self._subscribers.get(event_type, []):
            try:
                await callback(event_type, data)
            except Exception as e:
                logger.error(f"Error in event handler for '{event_type}': {e}")

    def get_history(self, event_type: str | None = None, limit: int = 100) -> list[tuple[str, Any]]:
        """Get recent event history."""
        if event_type:
            return [(t, d) for t, d in self._history if t == event_type][-limit:]
        return self._history[-limit:]


# Global event bus instance
event_bus = EventBus()


@asynccontextmanager
async def lifespan(app_name: str = "Sir-Kit"):
    """Application lifespan context manager."""
    logger.info(f"{app_name} starting up...")
    try:
        yield
    finally:
        logger.info(f"{app_name} shutting down...")


class Component:
    """Base class for all pipeline components."""

    def __init__(self, name: str):
        self.name = name
        self._running = False

    async def start(self) -> None:
        """Start the component."""
        self._running = True
        logger.info(f"Component '{self.name}' started")

    async def stop(self) -> None:
        """Stop the component."""
        self._running = False
        logger.info(f"Component '{self.name}' stopped")

    @property
    def is_running(self) -> bool:
        return self._running