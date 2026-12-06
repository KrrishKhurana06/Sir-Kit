"""
Sir-Kit main entry point.
"""
from __future__ import annotations

import asyncio
import signal
import sys
from pathlib import Path

from loguru import logger

from sirkit.config import load_config, get_config
from sirkit.voice.orchestrator import ConversationOrchestrator


def setup_logging() -> None:
    """Configure logging."""
    logger.remove()
    logger.add(
        sys.stderr,
        level="INFO",
        format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    )
    # File logging
    log_dir = Path("D:/Sir-Kit/data/logs")
    log_dir.mkdir(parents=True, exist_ok=True)
    logger.add(
        log_dir / "sirkit_{time:YYYY-MM-DD}.log",
        level="DEBUG",
        rotation="1 day",
        retention="30 days",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
    )


async def main() -> int:
    """Main entry point."""
    # Load configuration
    try:
        load_config()
        cfg = get_config()
        logger.info(f"Starting {cfg.name} v{cfg.version}")
    except Exception as e:
        logger.error(f"Failed to load configuration: {e}")
        return 1

    # Create orchestrator
    # Use mock LLM for now, real ASR/TTS
    orchestrator = ConversationOrchestrator(
        use_mock_asr=False,
        use_mock_tts=False,
        use_mock_llm=True,  # Mock LLM until llama.cpp server is ready
    )

    # Setup signal handlers
    loop = asyncio.get_event_loop()
    shutdown_event = asyncio.Event()

    def signal_handler():
        logger.info("Shutdown signal received")
        shutdown_event.set()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, signal_handler)
        except NotImplementedError:
            # Windows doesn't support add_signal_handler for all signals
            pass

    # State change callback
    async def on_state_change(state):
        logger.info(f"State changed: {state.value}")

    async def on_user_transcript(text: str):
        logger.info(f"User: {text}")

    async def on_assistant_response(text: str):
        logger.info(f"Assistant: {text}")

    async def on_metrics(metrics):
        logger.info(f"Metrics: {metrics.total_latency_ms:.0f}ms total "
                    f"(ASR: {metrics.asr_latency_ms:.0f}ms, "
                    f"LLM: {metrics.llm_latency_ms:.0f}ms, "
                    f"TTS: {metrics.tts_latency_ms:.0f}ms)")

    orchestrator.on_state_change = on_state_change
    orchestrator.on_user_transcript = on_user_transcript
    orchestrator.on_assistant_response = on_assistant_response
    orchestrator.on_metrics = on_metrics

    # Start orchestrator
    orchestrator_task = asyncio.create_task(orchestrator.start())

    # Wait for shutdown
    await shutdown_event.wait()
    logger.info("Shutting down...")

    # Stop orchestrator
    await orchestrator.stop()
    orchestrator_task.cancel()
    try:
        await orchestrator_task
    except asyncio.CancelledError:
        pass

    logger.info("Sir-Kit stopped")
    return 0


def cli() -> int:
    """CLI entry point for setuptools."""
    setup_logging()
    return asyncio.run(main())


if __name__ == "__main__":
    sys.exit(cli())