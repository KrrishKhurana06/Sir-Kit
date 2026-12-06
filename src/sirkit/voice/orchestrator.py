"""
Conversation orchestrator - ties together VAD, Wake Word, ASR, LLM, TTS.
"""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Callable, Awaitable

from loguru import logger

from sirkit.core import event_bus
from sirkit.voice.audio_io import AudioCapture, AudioPlayback, audio_session
from sirkit.voice.vad import SileroVAD, StreamingVAD
from sirkit.voice.wakeword import WakeWordManager, WakeWordMode
from sirkit.voice.asr import WhisperASR, MockASR, TranscriptionResult
from sirkit.voice.tts import PiperTTS, MockTTS, TTSResult
from sirkit.ai.llm import LLMManager, LLMMessage, MockLLMClient, LLMResponse


class ConversationState(Enum):
    STANDBY = "standby"
    LISTENING = "listening"
    PROCESSING = "processing"
    SPEAKING = "speaking"
    ERROR = "error"


@dataclass
class ConversationMetrics:
    """Metrics for a single conversation turn."""
    wake_word_latency_ms: float = 0.0
    vad_latency_ms: float = 0.0
    asr_latency_ms: float = 0.0
    llm_latency_ms: float = 0.0
    tts_latency_ms: float = 0.0
    total_latency_ms: float = 0.0
    ram_usage_mb: float = 0.0
    vram_usage_mb: float = 0.0


@dataclass
class TurnContext:
    """Context for a single conversation turn."""
    state: ConversationState = ConversationState.STANDBY
    user_text: str = ""
    assistant_text: str = ""
    metrics: ConversationMetrics = field(default_factory=ConversationMetrics)
    start_time: float = 0.0
    audio_buffer: list = field(default_factory=list)


class ConversationOrchestrator:
    """
    Main orchestrator for the voice conversation pipeline.

    Flow:
    STANDBY -> (wake word) -> LISTENING -> (VAD end) -> PROCESSING -> (ASR+LLM) -> SPEAKING -> (TTS done) -> STANDBY
    """

    def __init__(self, use_mock_asr: bool = False, use_mock_tts: bool = False, use_mock_llm: bool = True):
        self.use_mock_asr = use_mock_asr
        self.use_mock_tts = use_mock_tts
        self.use_mock_llm = use_mock_llm

        # Components (initialized in start())
        self.vad: Optional[SileroVAD] = None
        self.streaming_vad = None
        self.wakeword_mgr: Optional[WakeWordManager] = None
        self.asr: Optional[WhisperASR | MockASR] = None
        self.tts: Optional[PiperTTS | MockTTS] = None
        self.llm: Optional[LLMManager] = None

        # Runtime state
        self._capture: Optional[AudioCapture] = None
        self._playback: Optional[AudioPlayback] = None
        self._turn: TurnContext = TurnContext()
        self._running = False
        self._main_task: Optional[asyncio.Task] = None

        # Callbacks
        self.on_state_change: Optional[Callable[[ConversationState], Awaitable[None]]] = None
        self.on_user_transcript: Optional[Callable[[str], Awaitable[None]]] = None
        self.on_assistant_response: Optional[Callable[[str], Awaitable[None]]] = None
        self.on_metrics: Optional[Callable[[ConversationMetrics], Awaitable[None]]] = None

    async def initialize(self) -> None:
        """Initialize all components."""
        logger.info("Initializing conversation orchestrator...")

        # Initialize components in parallel where possible
        self.vad = SileroVAD()
        await self.vad.load()
        self.streaming_vad = StreamingVAD(self.vad)

        self.wakeword_mgr = WakeWordManager()
        await self.wakeword_mgr.initialize()

        # Handle both async and sync constructors
        if self.use_mock_asr:
            self.asr = MockASR()
        else:
            self.asr = WhisperASR()
        await self.asr.load()

        if self.use_mock_tts:
            self.tts = MockTTS()
        else:
            self.tts = PiperTTS()
        await self.tts.load()

        self.llm = LLMManager(use_mock=self.use_mock_llm)
        await self.llm.initialize()

        logger.info("All components initialized")

    async def start(self) -> None:
        """Start the conversation loop."""
        if self._running:
            return

        await self.initialize()
        self._running = True

        # Start audio session
        async with audio_session() as (capture, playback):
            self._capture = capture
            self._playback = playback

            # Start main loop
            self._main_task = asyncio.create_task(self._main_loop())
            logger.info("Conversation orchestrator started")
            try:
                await self._main_task
            except asyncio.CancelledError:
                pass

    async def stop(self) -> None:
        """Stop the conversation loop."""
        self._running = False
        if self._main_task:
            self._main_task.cancel()
            try:
                await self._main_task
            except asyncio.CancelledError:
                pass

        # Cleanup
        if self.asr:
            self.asr.unload()
        if self.tts:
            self.tts.unload()
        if self.llm:
            await self.llm.close()
        if self.wakeword_mgr:
            await self.wakeword_mgr.shutdown()

        logger.info("Conversation orchestrator stopped")

    async def _set_state(self, state: ConversationState) -> None:
        """Update conversation state and emit event."""
        self._turn.state = state
        await event_bus.emit("state_change", state)
        if self.on_state_change:
            await self.on_state_change(state)
        logger.debug(f"State: {state.value}")

    async def _main_loop(self) -> None:
        """Main conversation loop."""
        cfg = get_config()
        chunk_samples = int(cfg.audio.sample_rate_vad * 0.1)  # 100ms chunks

        while self._running:
            try:
                # Read audio chunk
                audio = await self._capture.read_resampled(chunk_samples)

                # Process based on current state
                if self._turn.state == ConversationState.STANDBY:
                    await self._handle_standby(audio)

                elif self._turn.state == ConversationState.LISTENING:
                    await self._handle_listening(audio)

                elif self._turn.state == ConversationState.PROCESSING:
                    # Processing is handled async, just wait
                    await asyncio.sleep(0.01)

                elif self._turn.state == ConversationState.SPEAKING:
                    # Speaking is handled by TTS callback
                    await asyncio.sleep(0.01)

            except Exception as e:
                logger.error(f"Error in main loop: {e}")
                await self._set_state(ConversationState.ERROR)
                await asyncio.sleep(1)
                await self._reset_turn()

    async def _handle_standby(self, audio: np.ndarray) -> None:
        """Handle audio in standby mode - listen for wake word."""
        # VAD processing (for potential future use)
        self.vad.process(audio)

        # Wake word detection
        result = await self.wakeword_mgr.process(audio)
        if result and result.detected:
            logger.info(f"Wake word detected: {result.model_name} (confidence: {result.confidence:.2f})")
            self._turn.metrics.wake_word_latency_ms = 0  # Instant in push-to-talk
            await self._set_state(ConversationState.LISTENING)
            self._turn.start_time = time.time()
            self._turn.audio_buffer = []
            # Emit wake word event
            await event_bus.emit("wake_word", result)

    async def _handle_listening(self, audio: np.ndarray) -> None:
        """Handle audio in listening mode - accumulate speech."""
        # Add to buffer
        self._turn.audio_buffer.append(audio)

        # Process VAD
        segments = self.streaming_vad.process(audio)

        if segments:
            # Speech segment completed
            speech_audio = np.concatenate(segments)
            duration = len(speech_audio) / 16000
            logger.info(f"Speech segment ended: {duration:.1f}s")

            # Switch to processing
            await self._set_state(ConversationState.PROCESSING)
            # Process asynchronously
            asyncio.create_task(self._process_speech(speech_audio))

        # Also check for timeout (max 30 seconds)
        if time.time() - self._turn.start_time > 30:
            logger.warning("Listening timeout")
            await self._reset_turn()

    async def _process_speech(self, audio: np.ndarray) -> None:
        """Process speech: ASR -> LLM -> TTS."""
        turn_start = time.time()

        try:
            # ASR
            asr_start = time.time()
            transcription: TranscriptionResult = await self.asr.transcribe(audio)
            self._turn.metrics.asr_latency_ms = (time.time() - asr_start) * 1000

            user_text = transcription.text.strip()
            if not user_text:
                logger.info("Empty transcription, ignoring")
                await self._reset_turn()
                return

            logger.info(f"User said: {user_text}")
            self._turn.user_text = user_text

            # Emit transcript event
            await event_bus.emit("user_transcript", user_text)
            if self.on_user_transcript:
                await self.on_user_transcript(user_text)

            # LLM
            llm_start = time.time()
            messages = [
                LLMMessage(role="system", content="You are Sir-Kit, a helpful personal assistant. Keep responses concise and natural."),
                LLMMessage(role="user", content=user_text),
            ]
            response: LLMResponse = await self.llm.chat(messages, stream=False)
            self._turn.metrics.llm_latency_ms = (time.time() - llm_start) * 1000

            assistant_text = response.content.strip()
            if not assistant_text:
                logger.warning("Empty LLM response")
                await self._reset_turn()
                return

            logger.info(f"Assistant: {assistant_text}")
            self._turn.assistant_text = assistant_text

            # Emit response event
            await event_bus.emit("assistant_response", assistant_text)
            if self.on_assistant_response:
                await self.on_assistant_response(assistant_text)

            # TTS
            tts_start = time.time()
            await self._set_state(ConversationState.SPEAKING)
            await self.tts.speak(assistant_text, self._playback)
            self._turn.metrics.tts_latency_ms = (time.time() - tts_start) * 1000

            # Total latency
            self._turn.metrics.total_latency_ms = (time.time() - turn_start) * 1000

            # Emit metrics
            await event_bus.emit("metrics", self._turn.metrics)
            if self.on_metrics:
                await self.on_metrics(self._turn.metrics)

            logger.info(f"Turn complete in {self._turn.metrics.total_latency_ms:.0f}ms "
                        f"(ASR: {self._turn.metrics.asr_latency_ms:.0f}ms, "
                        f"LLM: {self._turn.metrics.llm_latency_ms:.0f}ms, "
                        f"TTS: {self._turn.metrics.tts_latency_ms:.0f}ms)")

        except Exception as e:
            logger.error(f"Error processing speech: {e}")
        finally:
            await self._reset_turn()

    async def _reset_turn(self) -> None:
        """Reset turn state and return to standby."""
        self._turn = TurnContext()
        self.vad.reset()
        self.streaming_vad.vad.reset()
        self.wakeword_mgr.reset()
        await self._set_state(ConversationState.STANDBY)

    async def trigger_push_to_talk(self) -> None:
        """Manually trigger listening (for push-to-talk mode)."""
        if self.wakeword_mgr and self.wakeword_mgr.is_push_to_talk:
            if self._turn.state == ConversationState.STANDBY:
                self.wakeword_mgr.trigger_push_to_talk()
            elif self._turn.state == ConversationState.LISTENING:
                # Force end of listening
                await self._set_state(ConversationState.PROCESSING)
                if self._turn.audio_buffer:
                    speech_audio = np.concatenate(self._turn.audio_buffer)
                    asyncio.create_task(self._process_speech(speech_audio))