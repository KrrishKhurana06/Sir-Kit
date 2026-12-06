#!/usr/bin/env python
"""
Test script for the voice pipeline components.
Run with: python test_voice_pipeline.py
"""
from __future__ import annotations

import asyncio
import time
import numpy as np
from pathlib import Path

from loguru import logger

# Setup logging
logger.remove()
logger.add(lambda msg: print(msg, end=""), level="INFO", format="{time:HH:mm:ss} | {level: <8} | {message}")

from sirkit.config import load_config
from sirkit.voice.vad import create_vad
from sirkit.voice.wakeword import WakeWordManager, WakeWordMode
from sirkit.voice.asr import create_asr, MockASR
from sirkit.voice.tts import create_tts, MockTTS
from sirkit.ai.llm import LLMManager, MockLLMClient


async def test_vad():
    """Test Silero VAD."""
    print("\n=== Testing Silero VAD ===")
    vad = await create_vad()
    print("[OK] VAD loaded")

    # Test with silence
    silence = np.zeros(16000, dtype=np.float32)  # 1 second
    result = vad.process(silence)
    print(f"Silence: prob={result.speech_prob:.3f}, is_speech={result.is_speech}")

    # Test with simple tone (should not trigger as speech)
    t = np.linspace(0, 1, 16000, dtype=np.float32)
    tone = 0.5 * np.sin(2 * np.pi * 440 * t)
    result = vad.process(tone)
    print(f"Tone: prob={result.speech_prob:.3f}, is_speech={result.is_speech}")

    print("[OK] VAD test passed")


async def test_wakeword():
    """Test Wake Word Manager."""
    print("\n=== Testing Wake Word Manager ===")
    mgr = WakeWordManager()
    await mgr.initialize()
    print(f"Mode: {mgr.mode.value}")

    # Test push-to-talk
    if mgr.is_push_to_talk:
        mgr.trigger_push_to_talk()
        result = await mgr.process(np.zeros(1280, dtype=np.int16))
        print(f"Push-to-talk trigger: {result}")

    await mgr.shutdown()
    print("[OK] Wake Word Manager test passed")


async def test_asr(use_mock: bool = True):
    """Test ASR."""
    print("\n=== Testing ASR ===")
    if use_mock:
        asr = MockASR()
    else:
        asr = await create_asr(use_mock=False)
    await asr.load()

    # Test with silence
    silence = np.zeros(16000, dtype=np.float32)
    result = await asr.transcribe(silence)
    print(f"Silence transcription: '{result.text}' (lang={result.language})")

    asr.unload()
    print("[OK] ASR test passed")


async def test_tts(use_mock: bool = True):
    """Test TTS."""
    print("\n=== Testing TTS ===")
    if use_mock:
        tts = MockTTS()
    else:
        tts = await create_tts(use_mock=False)
    await tts.load()

    result = await tts.synthesize("Hello, this is a test.")
    print(f"Generated audio: {len(result.audio)} samples, {result.duration:.2f}s at {result.sample_rate}Hz")

    tts.unload()
    print("[OK] TTS test passed")


async def test_llm(use_mock: bool = True):
    """Test LLM."""
    print("\n=== Testing LLM ===")
    llm = LLMManager(use_mock=use_mock)
    await llm.initialize()

    from sirkit.ai.llm import LLMMessage
    messages = [
        LLMMessage(role="user", content="Hello, how are you?")
    ]

    response = await llm.chat(messages)
    print(f"Response: {response.content}")

    await llm.close()
    print("[OK] LLM test passed")


async def test_full_pipeline():
    """Test the full pipeline integration (mock mode)."""
    print("\n=== Testing Full Pipeline (Mock Mode) ===")

    from sirkit.voice.orchestrator import ConversationOrchestrator

    orchestrator = ConversationOrchestrator(
        use_mock_asr=True,
        use_mock_tts=True,
        use_mock_llm=True,
    )

    await orchestrator.initialize()
    print("[OK] Orchestrator initialized")

    # Test push-to-talk trigger
    await orchestrator.trigger_push_to_talk()
    print("[OK] Push-to-talk triggered")

    # Wait a bit for processing
    await asyncio.sleep(2)

    await orchestrator.stop()
    print("[OK] Full pipeline test passed")


async def main():
    """Run all tests."""
    print("=" * 50)
    print("SIR-KIT Voice Pipeline Component Tests")
    print("=" * 50)

    # Load config
    load_config()

    tests = [
        ("VAD", test_vad),
        ("Wake Word", test_wakeword),
        ("ASR (Mock)", lambda: test_asr(True)),
        ("TTS (Mock)", lambda: test_tts(True)),
        ("LLM (Mock)", lambda: test_llm(True)),
        ("Full Pipeline (Mock)", test_full_pipeline),
    ]

    passed = 0
    failed = 0

    for name, test_func in tests:
        try:
            start = time.time()
            await test_func()
            elapsed = time.time() - start
            print(f"  [OK] {name}: {elapsed:.2f}s")
            passed += 1
        except Exception as e:
            print(f"  [FAIL] {name}: FAILED - {e}")
            logger.exception(e)
            failed += 1

    print("\n" + "=" * 50)
    print(f"Results: {passed} passed, {failed} failed")
    print("=" * 50)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)