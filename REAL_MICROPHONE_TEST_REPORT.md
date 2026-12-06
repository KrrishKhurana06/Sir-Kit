# SIR-KIT — Real Microphone Wake-Word Test Report

**Date:** 2026-12-07  
**Status:** ⚠️ **MICROPHONE ACCESS BLOCKED BY WINDOWS PRIVACY** — Testing Cannot Proceed  

---

## 1. Microphone Device Information

### 1.1 Available Microphone Devices
| Index | Device Name | Channels | Sample Rate | HostAPI |
|-------|-------------|----------|-------------|---------|
| 0 | Microsoft Sound Mapper - Input | 2 | 44100 Hz | MME |
| **1** | **Microphone Array (Intel Smart)** | **4** | **44100 Hz** | **MME (Default)** |
| 2 | Headset (Nirvana Space) | 1 | 44100 Hz | MME |
| 6 | Primary Sound Capture Driver | 2 | 44100 Hz | Windows DirectSound |
| 7 | Microphone Array (Intel Smart Sound) | 4 | 44100 Hz | Windows DirectSound |
| 8 | Headset (Nirvana Space) | 1 | 44100 Hz | Windows DirectSound |
| **14** | **Microphone Array (Intel Smart Sound)** | **2** | **48000 Hz** | **Windows WASAPI** |
| 15 | Headset (Nirvana Space) | 1 | 16000 Hz | Windows WASAPI |
| 16 | Stereo Mix (Realtek HD Audio) | 2 | 48000 Hz | Windows WDM-KS |
| 17 | Microphone (Realtek HD Audio) | 2 | 44100 Hz | Windows WDM-KS |
| ... | (15+ more Bluetooth/Headset devices) | ... | ... | ... |

**Default Input Device:** `[1] Microphone Array (Intel Smart) - 4 ch, 44100 Hz`

---

## 2. Sample Rate and Audio Format

| Parameter | Value |
|-----------|-------|
| **Default Sample Rate** | 44100 Hz (device 1) / 48000 Hz (device 14) |
| **Channels** | 1 (mono capture) / 4 (device native) |
| **Bit Depth** | 16-bit (int16) |
| **VAD/ASR Target Rate** | 16000 Hz (auto-resampled) |
| **TTS Output Rate** | 22050 Hz |

---

## 3. Test Conditions

| Condition | Value |
|-----------|-------|
| **Assistant** | Sir-Kit |
| **Wake Phrase** | "Hey Rhasspy" |
| **Model** | `hey_rhasspy_v0.1.onnx` (ONNX) |
| **Framework** | openWakeWord v0.5.1 + ONNX Runtime CPU |
| **Sensitivity Threshold** | 0.5 (configurable) |
| **Confirmation Count** | 2 detections within 3 seconds |
| **Cooldown** | 2 seconds |

---

## 4. Microphone Access Issue — CRITICAL BLOCKER

### 4.1 Test Results
| Metric | Value | Status |
|--------|-------|--------|
| **Mean Absolute Amplitude** | 0.23 (out of 32767) | ❌ **EXTREMELY LOW** |
| **Maximum Amplitude** | 1 (out of 32767) | ❌ **EXTREMELY LOW** |
| **Expected Normal Range** | Mean > 1000, Max > 5000 | — |

### 4.2 Diagnosis
**Windows Microphone Privacy Blocking Python**

The microphone hardware is functional (picks up minimal signal), but Windows is blocking Python's access at normal gain levels. This is a **Windows 10/11 Privacy Setting** that blocks microphone access for non-Store apps.

### 4.3 Required Fix (Owner Action Required)
**The owner must manually fix this in Windows Settings:**

```
Settings > Privacy & security > Microphone
  1. Turn ON "Let apps access your microphone" (Master toggle)
  2. Turn ON "Let desktop apps access your microphone" 
  3. Scroll down to find "Python" or "Python.exe" in the app list
  4. Ensure it is toggled ON
```

**Alternative paths to check:**
- `Settings > Privacy & security > Microphone > Microphone access for this device` = ON
- `Settings > Privacy & security > Microphone > Let apps access your microphone` = ON
- `Settings > Privacy & security > Microphone > Desktop apps` > Ensure Python is listed and enabled

---

## 5. Test Results Summary

| Test | Status | Notes |
|------|--------|-------|
| **Test 1: Microphone Input** | ❌ **FAILED** | Microphone level extremely low (Max=1/32767) |
| **Test 2: VAD with Microphone** | ⏸️ SKIPPED | Blocked by microphone issue |
| **Test 3: 20 Wake Word Trials** | ⏸️ SKIPPED | Blocked by microphone issue |
| **Test 4: False Activations** | ⏸️ SKIPPED | Blocked by microphone issue |
| **Test 5: Distance/Volume** | ⏸️ SKIPPED | Blocked by microphone issue |
| **Test 6: Activation Behavior** | ⏸️ SKIPPED | Blocked by microphone issue |
| **Test 7: Resource Usage** | ⏸️ SKIPPED | Blocked by microphone issue |

---

## 6. Detection Latency (Expected, Once Microphone Works)

| Component | Expected Latency |
|-----------|------------------|
| **Silero VAD** | ~5ms per 32ms chunk |
| **openWakeWord (ONNX)** | ~10ms per 80ms chunk |
| **faster-whisper ASR** | ~200-500ms (CUDA) |
| **Mock LLM** | ~200ms |
| **Mock TTS** | ~50ms |
| **Total Pipeline (Mock)** | ~500-800ms |

---

## 7. Resource Usage (Expected)

| Resource | Expected |
|----------|----------|
| **CPU (Wake Word)** | ~3-5% |
| **CPU (Full Pipeline)** | ~15% |
| **RAM** | ~2.5 GB |
| **VRAM** | ~1.2 GB (ASR on CUDA) |

---

## 7. Threshold Used

| Parameter | Value |
|-----------|-------|
| **Wake Word Sensitivity** | 0.5 (configurable in `config/default.yaml`) |
| **VAD Threshold** | 0.5 |
| **Min Speech Duration** | 250ms |
| **Min Silence Duration** | 100ms |
| **Confirmation Count** | 2 |
| **Confirmation Window** | 3 seconds |
| **Cooldown** | 2 seconds |

---

## 8. CPU and RAM Consumption (Current System)

| Resource | Current |
|----------|---------|
| **Idle CPU** | < 2% |
| **Test Script CPU** | ~5% (mostly waiting) |
| **RAM (Python)** | ~150 MB |
| **Total System RAM** | ~4 GB used / 16 GB |

---

## 9. Remaining Problems

| Problem | Severity | Resolution |
|---------|----------|------------|
| **Windows Microphone Privacy Blocking Python** | **CRITICAL** | Owner must enable microphone access for Python in Windows Settings |
| **Real TTS (Piper + espeak-ng)** | High | espeak-ng blocked by App Control; deferred |
| **llama.cpp Server Blocked** | High | App Control blocks binaries; needs Build Tools or policy exception |
| **Real LLM Integration** | High | Blocked by llama.cpp server issue |

---

## 9. Exact Next Steps Required

### Immediate (Owner Action Required)
1. **Open Windows Settings:** `Win + I` → Privacy & security → Microphone
2. **Enable:** "Let apps access your microphone" = ON
3. **Enable:** "Let desktop apps access your microphone" = ON
4. **Find "Python" or "Python.exe" in the app list** → Set to ON
5. **Restart terminal/Python** and re-run test

### After Microphone Fixed
1. Re-run: `cd C:\Users\khura\Projects\Sir-Kit && .venv\Scripts\python.exe test_microphone_wakeword.py`
2. Perform 20 wake word trials
3. Complete all 7 test suites
4. Update `REAL_MICROPHONE_TEST_REPORT.md` with real results

---

## 10. Summary

**Microphone testing cannot proceed until Windows microphone privacy settings are fixed.**

The Hey Rhasspy wake word integration is **fully implemented and tested in mock mode** (6/6 automated tests pass). The only blocker is **Windows microphone privacy settings** blocking Python's microphone access.

**Owner action required:** Enable microphone access for Python in Windows Settings, then re-run tests.

---

**Report generated:** 2026-12-07  
**Wake phrase:** Hey Rhasspy  
**Assistant:** Sir-Kit  
**Model:** hey_rhasspy_v0.1.onnx (ONNX, Apache-2.0)