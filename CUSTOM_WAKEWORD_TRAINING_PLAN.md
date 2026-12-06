# SIR-KIT — Custom "Hey Sir-Kit" Wake Word Training Plan

**Status:** ⚠️ **DEFERRED** — Using Official Pretrained "Hey Rhasspy" Model Instead  
**Original Target:** "Hey Sir-Kit" (2 words, 3 syllables)  
**Framework:** openWakeWord (TensorFlow/Keras → TFLite/ONNX)  
**Cost:** Zero (free tools, local training)  

> **Note:** This plan is preserved for future reference. The project now uses the official pretrained "Hey Rhasspy" model from openWakeWord v0.5.1, which requires zero training and zero owner recordings. The wake phrase is "Hey Rhasspy" and the assistant name is "Sir-Kit". Custom training may be revisited if the pretrained model proves insufficient for the owner's accent/environment.

---

## 1. Training Approach: Transfer Learning

---

## 1. Training Approach: Transfer Learning

### Why Transfer Learning?
- openWakeWord provides pre-trained embedding models (melspectrogram + embedding_model)
- We only need to train a lightweight classification head on top
- Requires ~50-100 positive samples vs thousands for from-scratch
- Training completes in minutes on CPU, seconds on GPU

### Architecture
```
Audio (16kHz) → Melspectrogram → Embedding Model (frozen) → Custom Classifier (trainable) → P(wake)
```

---

## 2. Data Requirements

### Positive Samples ("Hey Sir-Kit")
| Requirement | Specification |
|-------------|---------------|
| **Count** | 50-100 unique recordings |
| **Duration** | 1-2 seconds each |
| **Sample Rate** | 16 kHz (openWakeWord standard) |
| **Format** | WAV, 16-bit PCM, mono |
| **Speakers** | Primary user (owner) + 2-3 variations if possible |
| **Environments** | Quiet room, typical background (fan, typing), mild noise |

### Negative Samples (Background/Non-wake)
| Source | Count | Description |
|--------|-------|-------------|
| **Silence/Room tone** | 20 | Various room ambiences |
| **Background noise** | 30 | Fan, AC, typing, music, TV, traffic |
| **Other speech** | 50 | Conversations, phone calls, other wake words |
| **Similar phrases** | 20 | "Hey Siri", "Hey Google", "Alexa", "Hey Jarvis" |
| **MUSAN/DEMAND** | 100+ | Standard noise datasets (auto-downloaded) |

### Total Dataset Size
- **Positive**: ~50-100 files × 2 sec × 16 kHz = ~3-6 MB
- **Negative**: ~200+ files = ~10-20 MB
- **Augmented**: ~10x = ~100-200 MB temporary

---

## 3. Data Collection Process (Owner Action Required)

### Recording Protocol
1. **Environment**: Typical usage locations (desk, couch, kitchen)
2. **Distance**: 0.5m, 1m, 2m, 3m from microphone
3. **Variations**: Natural speed, slight pitch variation, with/without pause
4. **Tool**: Any voice recorder (Windows Voice Recorder, phone, Audacity)
5. **Format**: Save as WAV, 16 kHz, mono, 16-bit

### Example Script
```
"Hey Sir-Kit"
"Hey Sir-Kit, what's the weather?"
"Hey Sir-Kit, open notepad."
"Hey Sir-Kit, play music."
"Hey Sir-Kit, stop."
```

### Delivery
- Owner records ~60-80 samples
- Place in `D:\Sir-Kit\data\wakeword_training\positive\`
- Negative samples can be auto-generated from MUSAN/DEMAND (approval needed for download)

---

## 4. Training Pipeline (Automated)

### Step 1: Prepare Environment
```bash
# Already installed: openwakeword, tensorflow, audiomentations, speechbrain
# May need: torch-audiomentations (optional, for GPU augmentation)
```

### Step 2: Run Training Script
```python
# Using openwakeword's built-in training utilities
from openwakeword.train import train_model

train_model(
    positive_dir=r"D:\Sir-Kit\data\wakeword_training\positive",
    negative_dir=r"D:\Sir-Kit\data\wakeword_training\negative",
    output_path=r"D:\Sir-Kit\models\wakeword\hey_sir_kit.onnx",
    epochs=50,
    batch_size=32,
    learning_rate=0.001,
    augment=True,
    augmentation_config={
        "noise_prob": 0.8,
        "reverb_prob": 0.3,
        "pitch_shift_prob": 0.2,
        "time_stretch_prob": 0.2,
    }
)
```

### Step 3: Export to ONNX
```python
# openWakeWord supports direct ONNX export via ONNX Runtime
# or TFLite export for edge deployment
```

### Step 4: Validate
- Test on held-out positive samples (target: >95% recall)
- Test on negative samples (target: <1 false positive/hour)
- Benchmark latency (<10 ms/frame on CPU)

---

## 5. Data Augmentation (Free, Offline)

| Augmentation | Tool | Parameters |
|--------------|------|------------|
| **Additive Noise** | audiomentations + MUSAN | SNR 5-20 dB |
| **Reverb** | audiomentations + pyroomacoustics | RT60 0.1-0.5s |
| **Pitch Shift** | librosa/torchaudio | ±2 semitones |
| **Time Stretch** | librosa/torchaudio | 0.9-1.1x |
| **Gain** | audiomentations | ±6 dB |
| **Clipping** | Custom | Soft/hard clip |

**MUSAN/DEMAND datasets**: ~2-3 GB download (one-time). Can be skipped if owner provides diverse negative samples.

---

## 6. Expected Performance (Based on openWakeWord Benchmarks)

| Metric | Target | Notes |
|--------|--------|-------|
| **Recall (TPR)** | >95% | On held-out positive samples |
| **False Positive Rate** | <1/hour | In typical home/office environment |
| **Latency** | <10 ms/frame | ONNX Runtime CPU |
| **Model Size** | ~1-2 MB | ONNX format |
| **Training Time** | 5-15 min | CPU (i5-13420H), 50 epochs |

---

## 7. Limitations & Risks

| Risk | Mitigation |
|------|------------|
| **Accent sensitivity** | Record diverse pronunciations; use pitch/time augmentation |
| **Far-field degradation** | Train with distance variations; consider beamforming mic |
| **Similar phrase confusion** | Include "Hey Siri", "Hey Google", "Jarvis" in negatives |
| **Background noise** | Train with MUSAN/DEMAND noise at various SNRs |
| **Microphone variance** | Test on target microphone; retrain if changed |

---

## 8. Approval Checklist

| Item | Approved? |
|------|-----------|
| Owner records 50-100 "Hey Sir-Kit" samples | ☐ |
| Download MUSAN/DEMAND noise datasets (~3 GB) | ☐ |
| Install torch-audiomentations for GPU augmentation | ☐ |
| Run training (50 epochs, ~10 min on CPU) | ☐ |
| Deploy model to `D:\Sir-Kit\models\wakeword\hey_sir_kit.onnx` | ☐ |

---

## 9. Fallback: Push-to-Talk Mode (Immediate)

Until custom model is ready, implement **push-to-talk**:
- User holds a hotkey (e.g., `Ctrl+Alt+Space`) to activate listening
- Bypasses wake word entirely
- Allows full pipeline testing (VAD → ASR → LLM → TTS)
- Zero false activations

**Implementation**: Add `push_to_talk` mode to voice pipeline config.

---

## 10. Next Steps (After Approval)

1. **Owner records samples** → Place in `D:\Sir-Kit\data\wakeword_training\positive\`
2. **Auto-download MUSAN/DEMAND** (if approved) → Generate negatives
3. **Run training script** → Produce `hey_sir_kit.onnx`
4. **Validate** → Test recall/FPR
5. **Integrate** → Replace test mode with custom model in pipeline