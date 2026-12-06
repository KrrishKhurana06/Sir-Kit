# SIR-KIT — Model Acquisition Report (Phase 1)

**Date:** 2026-12-04  
**Status:** Pending Owner Approval for Each Model  

---

## Current Disk Space (Pre-Download)

| Drive | Free Space | Safety Threshold | Status |
|-------|------------|------------------|--------|
| **C:** | 20.8 GB | — | ⚠️ Reduced from 23.4 GB (package installs) |
| **D:** | 98.9 GB | **>15 GB** | ✅ Primary model storage |
| **E:** | 17.8 GB | **>5 GB** | ✅ Volatile cache only |

---

## Candidate 1: Llama 3.1 8B Instruct Q4_K_M (Primary LLM)

| Property | Value |
|----------|-------|
| **Exact Model Name** | `Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf` |
| **Official Source** | Hugging Face: `bartowski/Meta-Llama-3.1-8B-Instruct-GGUF` |
| **Licence** | **Meta Llama 3.1 Community License** — permits free commercial use for entities with <700M monthly active users; requires attribution; prohibits use to improve other LLMs |
| **Commercial-Use Restrictions** | Allowed for personal/small business use; attribution required; cannot use outputs to train competing models |
| **Download Size** | ~4.7 GB (GGUF Q4_K_M quantization) |
| **Disk Consumption** | 4.7 GB on `D:\Sir-Kit\models\llm\` |
| **RAM Usage (CPU)** | ~2.0 GB (offloaded layers) + context buffer |
| **VRAM Usage (GPU)** | ~4.5 GB with `n_gpu_layers=30` (of 6 GB total, ~4 GB usable) |
| **Offline Functionality** | ✅ Fully offline after download |
| **Compatibility** | ✅ llama.cpp (requires Build Tools for Windows wheel); GGUF format; runs on RTX 3050 6GB with 30-layer GPU offload |
| **Notes** | **Blocker:** No pre-built Windows wheel on PyPI; requires Visual C++ Build Tools 2022 to compile `llama-cpp-python` from source, OR alternative approach (llamafile/llama.cpp server binary) |

---

## Candidate 2: Qwen2.5 3B Instruct Q4_K_M (Fallback LLM)

| Property | Value |
|----------|-------|
| **Exact Model Name** | `Qwen2.5-3B-Instruct-Q4_K_M.gguf` |
| **Official Source** | Hugging Face: `bartowski/Qwen2.5-3B-Instruct-GGUF` |
| **Licence** | **Apache-2.0** — permissive, commercial use allowed, attribution required |
| **Commercial-Use Restrictions** | None beyond attribution; no MAU limits |
| **Download Size** | ~1.9 GB (GGUF Q4_K_M quantization) |
| **Disk Consumption** | 1.9 GB on `D:\Sir-Kit\models\llm\` |
| **RAM Usage (CPU)** | ~0.8 GB (can fully offload to GPU) |
| **VRAM Usage (GPU)** | ~2.2 GB with `n_gpu_layers=999` (full offload) |
| **Offline Functionality** | ✅ Fully offline after download |
| **Compatibility** | ✅ llama.cpp; fits entirely in RTX 3050 VRAM; faster inference |
| **Notes** | Same `llama-cpp-python` build blocker applies; smaller model = less VRAM pressure |

---

## Candidate 3: faster-whisper small.en (ASR)

| Property | Value |
|----------|-------|
| **Exact Model Name** | `small.en` (CTranslate2 format) |
| **Official Source** | Hugging Face: `Systran/faster-whisper-small.en` (auto-downloaded by faster-whisper) |
| **Licence** | **MIT** — permissive, commercial use allowed |
| **Commercial-Use Restrictions** | None |
| **Download Size** | ~466 MB (model) + ~200 MB (tokenizer/config) |
| **Disk Consumption** | ~650 MB on `D:\Sir-Kit\models\asr\small.en\` |
| **RAM Usage** | ~1.2 GB (CPU) or ~1.0 GB VRAM (GPU) |
| **VRAM Usage** | ~1.0 GB with `device=cuda, compute_type=int8_float16` |
| **Offline Functionality** | ✅ Fully offline after first download |
| **Compatibility** | ✅ faster-whisper + CTranslate2; CUDAExecutionProvider available; RTX 3050 compatible |

---

## Candidate 4: Piper TTS — en_US-lessac-medium (TTS)

| Property | Value |
|----------|-------|
| **Exact Model Name** | `en_US-lessac-medium.onnx` + `en_US-lessac-medium.onnx.json` |
| **Official Source** | GitHub Releases: `rhasspy/piper` (v1.2.0+) or Hugging Face: `rhasspy/piper-voices` |
| **Licence** | **MIT** (model) / **CC-BY-4.0** (voice data) — both permissive |
| **Commercial-Use Restrictions** | Attribution required for CC-BY-4.0 voice data |
| **Download Size** | ~45 MB (ONNX model) + ~2 KB (config) |
| **Disk Consumption** | ~45 MB on `D:\Sir-Kit\models\tts\` |
| **RAM Usage** | ~80 MB (CPU) / minimal VRAM |
| **VRAM Usage** | None required (runs on CPU via ONNX Runtime) |
| **Offline Functionality** | ✅ Fully offline after download |
| **Compatibility** | ✅ Piper + ONNX Runtime (CUDAExecutionProvider available); RTX 3050 compatible |

---

## Candidate 5: openWakeWord — hey_jarvis (Wake Word)

| Property | Value |
|----------|-------|
| **Exact Model Name** | `hey_jarvis.tflite` (TensorFlow Lite) |
| **Official Source** | GitHub: `dscripka/openWakeWord` → `models/hey_jarvis.tflite` |
| **Licence** | **Apache-2.0** — permissive, commercial use allowed |
| **Commercial-Use Restrictions** | None beyond attribution |
| **Download Size** | ~20 KB (TFLite model) |
| **Disk Consumption** | ~20 KB on `D:\Sir-Kit\models\wakeword\` |
| **RAM Usage** | <1 MB |
| **VRAM Usage** | None (runs on CPU) |
| **Offline Functionality** | ✅ Fully offline |
| **Compatibility** | ✅ openWakeWord + TensorFlow Lite runtime (CPU); no GPU needed |

---

## Aggregate Storage Impact (If All Approved)

| Category | Size | Location |
|----------|------|----------|
| Llama 3.1 8B Q4_K_M | 4.7 GB | D:\Sir-Kit\models\llm\ |
| Qwen2.5 3B Q4_K_M | 1.9 GB | D:\Sir-Kit\models\llm\ |
| faster-whisper small.en | 0.65 GB | D:\Sir-Kit\models\asr\ |
| Piper en_US-lessac-medium | 0.05 GB | D:\Sir-Kit\models\tts\ |
| openWakeWord hey_jarvis | 0.00002 GB | D:\Sir-Kit\models\wakeword\ |
| **Total Models** | **~7.3 GB** | **D:\Sir-Kit\models\** |
| D: Free After | ~91.6 GB | ✅ Well above 15 GB threshold |

---

## Critical Blocker: llama-cpp-python on Windows

| Issue | Detail |
|-------|--------|
| **No Windows Wheels** | PyPI only provides source distributions (sdist) for `llama-cpp-python` |
| **abetlen Repo** | Provides only Linux (manylinux) CUDA wheels; no Windows wheels |
| **Compilation Required** | Building from source requires **Visual C++ Build Tools 2022** (MSVC, CMake, nmake) |
| **Current Policy** | Owner prohibited Build Tools installation without separate approval |
| **Alternatives** | 1. Install Build Tools (requires approval)<br>2. Use `llamafile` (single binary, no Python binding)<br>3. Use `llama.cpp` server binary + REST API (no Python binding)<br>4. Defer LLM to later phase; test voice pipeline with mock LLM |

---

## Recommendation

**Request approval for:**

1. **Visual C++ Build Tools 2022** installation (one-time, enables `llama-cpp-python` compilation)
   - Required for: `llama-cpp-python`, `chromadb` HNSW index (`hnswlib`), future native extensions
   - Command: `winget install Microsoft.VisualStudio.2022.BuildTools --override "--add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"`

2. **Model Downloads** (in priority order):
   - `faster-whisper small.en` (auto-download on first use) — ✅ No blocker
   - `piper en_US-lessac-medium` — ✅ No blocker
   - `openWakeWord hey_jarvis` — ✅ No blocker
   - `Qwen2.5-3B-Instruct-Q4_K_M` — ⚠️ Requires Build Tools or alternative
   - `Llama-3.1-8B-Instruct-Q4_K_M` — ⚠️ Requires Build Tools or alternative

**Immediate next step without Build Tools:** Proceed with voice pipeline (VAD → Wake Word → ASR → TTS) using mock LLM, download ASR/TTS/Wake models, measure component latencies. Defer LLM integration until Build Tools decision.

---

## Owner Approval Required

| Action | Approve? |
|--------|----------|
| Install Visual C++ Build Tools 2022 | ☐ Yes / ☐ No |
| Download faster-whisper small.en (~650 MB) | ☐ Yes / ☐ No |
| Download Piper en_US-lessac-medium (~45 MB) | ☐ Yes / ☐ No |
| Download openWakeWord hey_jarvis (~20 KB) | ☐ Yes / ☐ No |
| Download Qwen2.5-3B-Instruct-Q4_K_M (~1.9 GB) | ☐ Yes / ☐ No (pending Build Tools) |
| Download Llama-3.1-8B-Instruct-Q4_K_M (~4.7 GB) | ☐ Yes / ☐ No (pending Build Tools) |

---