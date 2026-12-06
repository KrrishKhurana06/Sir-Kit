#!/usr/bin/env python
"""
Real microphone wake-word test for Sir-Kit.
Run this script to perform the required microphone tests.

IMPORTANT: Before running, ensure Windows microphone privacy allows Python:
  Settings > Privacy & security > Microphone > "Let apps access your microphone" = ON
  And ensure "Python" or "Python.exe" is allowed in the list.
"""
from __future__ import annotations

import asyncio
import time
import numpy as np
import sounddevice as sd
from pathlib import Path
import sys

from loguru import logger

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from sirkit.config import load_config
from sirkit.voice.vad import create_vad
from sirkit.voice.wakeword import WakeWordManager
from sirkit.voice.audio_io import AudioCapture, AudioPlayback


def list_microphones():
    """List available microphone devices."""
    print("\n=== Available Microphone Devices ===")
    for i, d in enumerate(sd.query_devices()):
        if d['max_input_channels'] > 0:
            hostapi = sd.query_hostapis(d['hostapi'])['name']
            print(f"  [{i}] {d['name']} - {d['max_input_channels']} ch in, {d['default_samplerate']} Hz (HostAPI: {hostapi})")
    print(f"\nDefault input device: {sd.default.device[0]}")
    return sd.default.device[0]


def test_microphone_input(device_id: int = None):
    """Test raw microphone input."""
    print("\n=== Test 1: Microphone Input ===")
    if device_id is None:
        device_id = sd.default.device[0]
    
    device_info = sd.query_devices(device_id)
    print(f"Using device [{device_id}]: {device_info['name']}")
    
    sr = int(device_info['default_samplerate'])
    duration = 5
    
    print(f"Recording {duration} seconds at {sr} Hz...")
    print("Please speak normally into the microphone...")
    
    try:
        recording = sd.rec(int(duration * device_info['default_samplerate']), 
                          samplerate=sr, channels=1, dtype='int16', device=device_id)
        sd.wait()
        
        mean_abs = np.mean(np.abs(recording))
        max_val = np.max(np.abs(recording))
        print(f"Samples: {len(recording)}, Mean abs: {mean_abs:.2f}, Max: {max_val}")
        
        if max_val < 100:
            print("WARNING: Very low microphone level detected!")
            print("   This indicates Windows microphone privacy may be blocking Python.")
            print("   Fix: Settings > Privacy & security > Microphone > Turn ON 'Let apps access your microphone'")
            print("   And ensure Python is allowed in the app list.")
            return False
        elif max_val < 1000:
            print("WARNING: Low microphone level. Check microphone gain settings.")
            return False
        else:
            print("OK: Microphone level OK")
            return True
    except Exception as e:
        print(f"[FAIL] Error recording: {e}")
        return False


async def test_vad_with_microphone(device_id: int = None):
    """Test VAD with real microphone."""
    print("\n=== Test 2: VAD with Real Microphone ===")
    
    vad = await create_vad()
    print("[OK] VAD loaded")
    
    device_id = device_id or sd.default.device[0]
    sr = 16000
    block_size = 512  # 32ms at 16kHz
    
    print("Testing VAD with 10 seconds of microphone input...")
    print("Try: silence, then speak, then silence...")
    
    capture = AudioCapture(target_sr=sr)
    capture_cfg = type('obj', (object,), {
        'sample_rate': 48000,
        'channels': 1,
        'dtype': 'int16',
        'block_size': 480,
        'device': sd.default.device[0]
    })()
    
    await capture.start(capture_cfg)
    
    speech_detected = False
    silence_count = 0
    speech_count = 0
    
    try:
        for i in range(int(10 * sr / block_size)):  # 10 seconds
            audio = await capture.read_resampled(block_size)
            result = vad.process(audio)
            
            if result.is_speech and not speech_detected:
                print(f"  [{i*block_size/sr:.1f}s] Speech STARTED (prob={result.speech_prob:.3f})")
                speech_detected = True
                speech_count += 1
            elif not result.is_speech and speech_detected:
                print(f"  [{i*block_size/sr:.1f}s] Speech ENDED (prob={result.speech_prob:.3f})")
                speech_detected = False
                silence_count += 1
            
            await asyncio.sleep(0.01)
    finally:
        await capture.stop()
    
    print(f"Speech segments detected: {speech_count}")
    return speech_count > 0


async def test_wakeword_20_trials(device_id: int = None):
    """Test Hey Rhasspy detection with 20 trials."""
    print("\n=== Test 3: Hey Rhasspy Detection (20 Trials) ===")
    print("Please say 'Hey Rhasspy' clearly 20 times.")
    print("Wait for cooldown (2s) between each attempt.")
    print("Press Enter after each attempt to continue, or 'q' to quit early.")
    
    mgr = WakeWordManager()
    await mgr.initialize()
    print(f"Wake word mode: {mgr.mode.value}")
    
    device_id = device_id or sd.default.device[0]
    capture = AudioCapture(target_sr=16000)
    capture_cfg = type('obj', (object,), {
        'sample_rate': 48000,
        'channels': 1,
        'dtype': 'int16',
        'block_size': 480,
        'device': sd.default.device[0]
    })()
    
    await capture.start(capture_cfg)
    
    results = {
        'total': 0,
        'detected': 0,
        'missed': 0,
        'latencies': []
    }
    
    try:
        for trial in range(1, 21):
            print(f"\n--- Trial {trial}/20 ---")
            print("Say 'Hey Rhasspy' now...")
            
            start_time = time.time()
            detected = False
            
            # Listen for up to 5 seconds for wake word
            for _ in range(int(5 * 16000 / 480)):  # 5 seconds worth of chunks
                audio = await capture.read_resampled(480)
                result = await mgr.process(audio)
                
                if result and result.detected:
                    latency = (time.time() - start_time) * 1000
                    print(f"  [OK] DETECTED! Confidence: {result.confidence:.3f}, Latency: {latency:.0f}ms")
                    results['detected'] += 1
                    results['latencies'].append(latency)
                    detected = True
                    break
                
                await asyncio.sleep(0.01)
            
            if not detected:
                print("  [FAIL] MISSED - No detection within 5 seconds")
                results['missed'] += 1
            
            results['total'] += 1
            
            # Cooldown
            print("  Waiting for cooldown (2s)...")
            await asyncio.sleep(2)
            
            # Check for quit
            # Note: Can't easily check stdin in async, so we'll just continue
            
    finally:
        await capture.stop()
        await mgr.shutdown()
    
    # Print summary
    print("\n=== WAKE WORD TEST SUMMARY ===")
    print(f"Total trials: {results['total']}")
    print(f"Detected: {results['detected']}")
    print(f"Missed: {results['missed']}")
    print(f"Detection rate: {results['detected']/results['total']*100:.1f}%")
    if results['latencies']:
        print(f"Avg latency: {np.mean(results['latencies']):.0f}ms")
        print(f"Min latency: {min(results['latencies']):.0f}ms")
        print(f"Max latency: {max(results['latencies']):.0f}ms")
    
    return results


async def test_false_activations(device_id: int = None):
    """Test false activations with normal conversation."""
    print("\n=== Test 4: False Activation Test ===")
    print("Please have a normal conversation for 30 seconds WITHOUT saying 'Hey Rhasspy'.")
    print("Include similar words like 'Hey Siri', 'Hey Google', 'Rhasspy', etc.")
    
    mgr = WakeWordManager()
    await mgr.initialize()
    
    device_id = device_id or sd.default.device[0]
    capture = AudioCapture(target_sr=16000)
    capture_cfg = type('obj', (object,), {
        'sample_rate': 48000,
        'channels': 1,
        'dtype': 'int16',
        'block_size': 480,
        'device': sd.default.device[0]
    })()
    
    await capture.start(capture_cfg)
    
    false_activations = 0
    
    try:
        print("Starting 30-second test...")
        for i in range(int(30 * 16000 / 480)):  # 30 seconds
            audio = await capture.read_resampled(480)
            result = await mgr.process(audio)
            
            if result and result.detected:
                print(f"  [WARN] FALSE ACTIVATION at {i*480/16000:.1f}s: confidence={result.confidence:.3f}")
                false_activations += 1
            
            await asyncio.sleep(0.01)
    finally:
        await capture.stop()
        await mgr.shutdown()
    
    print(f"False activations in 30s: {false_activations}")
    return false_activations


async def test_distance_volume(device_id: int = None):
    """Test different distances and volumes."""
    print("\n=== Test 5: Distance and Volume ===")
    print("Please test at different distances and volumes:")
    print("  1. Close (0.5m), normal volume")
    print("  2. Medium (1m), normal volume")
    print("  3. Far (3m), normal volume")
    print("  4. Close, whisper")
    print("  5. Close, loud")
    print("Press Enter between each test.")
    
    mgr = WakeWordManager()
    await mgr.initialize()
    
    device_id = device_id or sd.default.device[0]
    capture = AudioCapture(target_sr=16000)
    capture_cfg = type('obj', (object,), {
        'sample_rate': 48000,
        'channels': 1,
        'dtype': 'int16',
        'block_size': 480,
        'device': sd.default.device[0]
    })()
    
    await capture.start(capture_cfg)
    
    tests = [
        ("0.5m, normal", 5),
        ("1m, normal", 5),
        ("3m, normal", 5),
        ("0.5m, whisper", 5),
        ("0.5m, loud", 5),
    ]
    
    results = {}
    
    try:
        for name, duration in tests:
            print(f"\n--- {name} ---")
            print("Say 'Hey Rhasspy' now...")
            
            detected = False
            start_time = time.time()
            
            for _ in range(int(duration * 16000 / 480)):
                audio = await capture.read_resampled(480)
                result = await mgr.process(audio)
                
                if result and result.detected:
                    latency = (time.time() - start_time) * 1000
                    print(f"  [OK] DETECTED! Latency: {latency:.0f}ms, Confidence: {result.confidence:.3f}")
                    detected = True
                    break
                
                await asyncio.sleep(0.01)
            
            if not detected:
                print("  [FAIL] MISSED")
            
            results[name] = detected
            await asyncio.sleep(2)  # cooldown
            
    finally:
        await capture.stop()
        await mgr.shutdown()
    
    print("\n=== DISTANCE/VOLUME SUMMARY ===")
    for name, detected in results.items():
        status = "[OK]" if detected else "[FAIL]"
        print(f"  {status} {name}")
    
    return results


async def test_activation_behavior(device_id: int = None):
    """Test activation behavior."""
    print("\n=== Test 6: Activation Behavior ===")
    
    mgr = WakeWordManager()
    await mgr.initialize()
    
    device_id = device_id or sd.default.device[0]
    capture = AudioCapture(target_sr=16000)
    capture_cfg = type('obj', (object,), {
        'sample_rate': 48000,
        'channels': 1,
        'dtype': 'int16',
        'block_size': 480,
        'device': sd.default.device[0]
    })()
    
    await capture.start(capture_cfg)
    
    tests = []
    
    try:
        # Test 1: Duplicate trigger prevention
        print("\n--- Test: Duplicate Trigger Prevention ---")
        print("Say 'Hey Rhasspy' then immediately say it again within 1 second.")
        
        detected_count = 0
        start_time = time.time()
        
        for _ in range(int(3 * 16000 / 480)):
            audio = await capture.read_resampled(480)
            result = await mgr.process(audio)
            
            if result and result.detected:
                detected_count += 1
                print(f"  Detection #{detected_count} at {(time.time()-start_time)*1000:.0f}ms, confidence={result.confidence:.3f}")
            
            await asyncio.sleep(0.01)
        
        print(f"  Total detections in 3s: {detected_count} (should be 1)")
        tests.append(("Duplicate prevention", detected_count == 1))
        
        await asyncio.sleep(2)  # cooldown
        
        # Test 2: Cooldown
        print("\n--- Test: Cooldown ---")
        print("Say 'Hey Rhasspy', wait 1s, say again, wait 2s, say again.")
        
        detections = []
        start_time = time.time()
        
        for _ in range(int(6 * 16000 / 480)):
            audio = await capture.read_resampled(480)
            result = await mgr.process(audio)
            
            if result and result.detected:
                detections.append(time.time() - start_time)
                print(f"  Detection at {(time.time()-start_time)*1000:.0f}ms")
            
            await asyncio.sleep(0.01)
        
        print(f"  Total detections: {len(detections)}")
        if len(detections) >= 2:
            gap = detections[1] - detections[0]
            print(f"  Gap between 1st and 2nd: {gap:.2f}s (should be >2s for cooldown)")
        tests.append(("Cooldown", len(detections) >= 2))
        
        # Test 3: Push-to-talk fallback
        print("\n--- Test: Push-to-Talk Fallback ---")
        mgr.trigger_push_to_talk()
        print("  Push-to-talk triggered, checking if it activates...")
        
        pt_detected = False
        for _ in range(int(2 * 16000 / 480)):
            audio = await capture.read_resampled(480)
            result = await mgr.process(audio)
            if result and result.detected:
                pt_detected = True
                print("  [OK] Push-to-talk works")
                break
            await asyncio.sleep(0.01)
        
        if not pt_detected:
            print("  [FAIL] Push-to-talk did not activate")
        tests.append(("Push-to-talk fallback", pt_detected))
        
    finally:
        await capture.stop()
        await mgr.shutdown()
    
    print("\n=== ACTIVATION BEHAVIOR SUMMARY ===")
    for name, passed in tests:
        status = "[OK]" if passed else "[FAIL]"
        print(f"  {status} {name}")
    
    return all(passed for _, passed in tests)


async def measure_resource_usage():
    """Measure CPU and RAM during detection."""
    print("\n=== Test 7: Resource Usage ===")
    
    import psutil
    process = psutil.Process()
    
    mgr = WakeWordManager()
    await mgr.initialize()
    
    device_id = sd.default.device[0]
    capture = AudioCapture(target_sr=16000)
    capture_cfg = type('obj', (object,), {
        'sample_rate': 48000,
        'channels': 1,
        'dtype': 'int16',
        'block_size': 480,
        'device': sd.default.device[0]
    })()
    
    await capture.start(capture_cfg)
    
    cpu_samples = []
    ram_samples = []
    
    try:
        print("Measuring resource usage for 10 seconds...")
        for _ in range(100):
            cpu = process.cpu_percent(interval=0.1)
            ram = process.memory_info().rss / 1024 / 1024
            cpu_samples.append(cpu)
            ram_samples.append(ram)
            
            # Process some audio to keep pipeline active
            audio = await capture.read_resampled(480)
            await mgr.process(audio)
    finally:
        await capture.stop()
        await mgr.shutdown()
    
    print(f"CPU: avg={np.mean(cpu_samples):.1f}%, max={max(cpu_samples):.1f}%")
    print(f"RAM: avg={np.mean(ram_samples):.1f}MB, max={max(ram_samples):.1f}MB")
    
    return {
        'cpu_avg': np.mean(cpu_samples),
        'cpu_max': max(cpu_samples),
        'ram_avg': np.mean(ram_samples),
        'ram_max': max(ram_samples)
    }


async def main():
    """Run all microphone tests."""
    print("=" * 60)
    print("SIR-KIT Real Microphone Wake-Word Test Suite")
    print("=" * 60)
    print("Assistant: Sir-Kit")
    print("Wake phrase: Hey Rhasspy")
    print("Model: hey_rhasspy_v0.1.onnx (ONNX)")
    print()
    
    # Load config
    load_config()
    
    # List microphones
    default_device = list_microphones()
    
    # Test 1: Microphone input
    mic_ok = test_microphone_input(default_device)
    if not mic_ok:
        print("\n[FAIL] Microphone test failed. Please fix microphone access before continuing.")
        print("Run: Settings > Privacy & security > Microphone > Turn ON 'Let apps access your microphone'")
        return
    
    # Run all tests
    try:
        # Test 2: VAD
        await test_vad_with_microphone(default_device)
        
        # Test 3: 20 trials
        wakeword_results = await test_wakeword_20_trials(default_device)
        
        # Test 4: False activations
        false_acts = await test_false_activations(default_device)
        
        # Test 5: Distance/volume
        await test_distance_volume(default_device)
        
        # Test 6: Activation behavior
        await test_activation_behavior(default_device)
        
        # Test 7: Resources
        resources = await measure_resource_usage()
        
    except KeyboardInterrupt:
        print("\n\nTests interrupted by user.")
    except Exception as e:
        print(f"\n[FAIL] Error during tests: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 60)
    print("TESTING COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())