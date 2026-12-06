import asyncio
import numpy as np
from sirkit.config import load_config
from sirkit.voice.asr import create_asr
from sirkit.voice.tts import create_tts


async def test():
    load_config()

    # Test real ASR
    print("Loading real ASR...")
    asr = await create_asr(use_mock=False)
    await asr.load()
    print("ASR loaded")

    # Test real TTS
    print("Loading real TTS...")
    tts = await create_tts(use_mock=False)
    await tts.load()
    print("TTS loaded")

    # Test ASR with silence
    silence = np.zeros(16000, dtype=np.float32)
    result = await asr.transcribe(silence)
    print(f"ASR result: \"{result.text}\"")

    # Test TTS
    result = await tts.synthesize("Hello, this is a test of the real Piper TTS.")
    print(f"TTS: {len(result.audio)} samples, {result.duration:.2f}s")

    asr.unload()
    tts.unload()
    print("Real ASR/TTS test passed!")


if __name__ == "__main__":
    asyncio.run(test())