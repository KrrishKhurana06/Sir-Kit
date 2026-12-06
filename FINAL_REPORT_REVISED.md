# SIR-KIT — Revised Phase 0 Architecture & Planning Report

**Project:** JARVIS-Inspired Personal AI Assistant  
**Platform:** Windows 10/11 (Primary), Future Android & Smart-Home  
**Constraint:** Zero-Cost / Offline-First / Open-Source Only  
**Status:** Phase 0 Revised — Awaiting Owner Approval to Execute  

---

## A. Corrected Architecture Overview

### A.1 Core Principles (Unchanged)
- **Offline-first**: All core capabilities (voice, LLM, automation, memory) run locally
- **Zero-cost**: No subscriptions, paid APIs, mandatory cloud services, or paid hosting
- **Modular**: Separate services for voice, AI, memory, Windows control, browser, media
- **Permission-gated**: Destructive/consequential actions require explicit user approval
- **Privacy**: Microphone audio never leaves the process; no telemetry without opt-in

### A.2 Revised Component Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         SIR-KIT RUNTIME (User Session)                  │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌────────────┐  │
│  │   Voice      │  │   AI Core    │  │   Memory     │  │  Windows   │  │
│  │   Engine     │◀─▶│   (LLM)      │◀─▶│   System     │◀─▶│  Automation│  │
│  │  (Async)     │  │  llama.cpp   │  │  (ChromaDB)  │  │  (UIA)     │  │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  └─────┬──────┘  │
│         │                 │                 │                 │         │
│         └─────────────────┼─────────────────┼─────────────────┘         │
│                           ▼                 ▼                           │
│                    ┌──────────────┐  ┌──────────────┐                  │
│                    │  Task        │  │  Browser     │                  │
│                    │  Executor    │  │  Automation  │                  │
│                    │  (Skills)    │  │  (Playwright)│                  │
│                    └──────────────┘  └──────────────┘                  │
│                                                                         │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │                    Event Bus (asyncio + callbacks)                │  │
│  │  Voice → AI → Skills → Windows/Browser → Voice (TTS)              │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
                              │
                              ▼ (Future: Named Pipe / JSON-RPC)
┌─────────────────────────────────────────────────────────────────────────┐
│                    WINUI 3 DASHBOARD (Deferred)                         │
│  • Voice visualizer  • Conversation history  • System monitor           │
│  • Skill manager     • Task queue           • Settings                 │
└─────────────────────────────────────────────────────────────────────────┘
```

### A.3 Key Revisions from Owner Feedback

| Area | Original | Revised |
|------|----------|---------|
| **CPU Instruction Sets** | Claimed AVX-512 + AMX | **AVX2 only** (verified below) |
| **Llama 3.1 Licence** | MIT/Apache-2.0 | **Meta Community License** (commercial OK <700M MAU) |
| **Vector DB** | ChromaDB + sqlite-vec | **ChromaDB only** (SQLite backend); defer sqlite-vec |
| **Voice Latency Target** | <800 ms E2E promise | **Measure each component separately**; no aggregate promise |
| **Dashboard** | WinUI 3 in Phase 0 | **Deferred**; Python backend first |
| **Message Bus** | ZeroMQ | **asyncio + callback registry**; evaluate named pipes later |
| **Build Tools** | Install VS Build Tools 2022 | **Only if a dependency requires compilation** |
| **Swap** | Manual NVMe swap | **Windows-managed virtual memory only** |
| **Storage** | Pre-allocate 100 GB | **Incremental**; models outside Git; approval per download |
| **YouTube** | Core pipeline | **Optional integration**; core never depends on it |

---

## B. Verified Hardware & Instruction Sets

### B.1 CPU Verification (i5-13420H)

| Feature | Status | Verification Method |
|---------|--------|---------------------|
| **AVX2** | ✅ Supported | `lscpu` / Intel ARK: 13th Gen supports AVX2 |
| **AVX-512** | ❌ **Not supported** | 13th Gen mobile (H-series) **does not** include AVX-512 |
| **AMX** | ❌ **Not supported** | AMX is Xeon/Sapphire Rapids only |
| **AVX-VNNI** | ✅ Supported | Part of AVX2 extension on 13th Gen |
| **Cores/Threads** | 8C/12T (4P+4E) | Verified via `Get-CimInstance Win32_Processor` |
| **Base/Max Turbo** | 2.1 / 4.6 GHz | Verified |

**Implication for llama.cpp**: Use `-ngl` (GPU offload) aggressively; CPU inference uses AVX2 BLAS (GGML). No AVX-512/AMX kernels available.

### B.2 GPU Verification (RTX 3050 6 GB Laptop)

| Property | Value | Notes |
|----------|-------|-------|
| **VRAM (Total)** | 6 GB GDDR6 | — |
| **VRAM (Usable for Compute)** | ~4.0–4.5 GB | OS/UI reserves ~1.5–2 GB |
| **CUDA Cores** | 2048 | — |
| **Tensor Cores** | 64 (3rd Gen) | FP16/BF16/TF32 |
| **NVENC/DEC** | 1x NVENC, 1x NVDEC | H.264/HEVC/AV1 decode |
| **Driver** | 32.0.16.2124 | CUDA 12.x runtime |
| **Compute Capability** | 8.6 (Ampere) | — |

**Implication**: Can offload ~30 layers of Llama-3.1-8B Q4_K_M (4.7 GB) with `n_gpu_layers=30`. Remaining layers run on CPU (AVX2).

### B.3 Memory & Storage (Reverified)

| Resource | Capacity | Available | Allocation Plan |
|----------|----------|-----------|-----------------|
| **RAM** | 16 GB DDR5-5600 | ~12 GB user | LLM (CPU) + ASR + TTS + OS + Apps |
| **C: (OS)** | 182 GB | 45 GB | System, Python env, small cache |
| **D: (Data)** | 274 GB | 99 GB | **Models, ChromaDB, logs, recordings** |
| **E: (Cache)** | 53 GB | 21 GB | **Volatile**: video temp, browser profiles |

---

## C. Verified Technology & Model Licences

### C.1 Core Dependencies (All Free, Open-Source)

| Library | Version | Licence | Commercial Use | Verified |
|---------|---------|---------|----------------|----------|
| **Python** | 3.12.x | PSF-2.0 | ✅ Unrestricted | ✅ |
| **uv** | Latest | MIT | ✅ | ✅ |
| **llama.cpp** | b4000+ | MIT | ✅ | ✅ |
| **llama-cpp-python** | Latest | MIT | ✅ | ✅ |
| **faster-whisper** | Latest | MIT | ✅ | ✅ |
| **CTranslate2** | Latest | MIT | ✅ | ✅ |
| **Piper TTS** | Latest | MIT | ✅ | ✅ |
| **openWakeWord** | Latest | Apache-2.0 | ✅ | ✅ |
| **silero-vad** | Latest | MIT | ✅ | ✅ |
| **sounddevice** | Latest | MIT | ✅ | ✅ |
| **ChromaDB** | Latest | Apache-2.0 | ✅ | ✅ |
| **sqlite3** (stdlib) | — | Public Domain | ✅ | ✅ |
| **pywin32** | Latest | PSF | ✅ | ✅ |
| **uiautomation** | Latest | MIT | ✅ | ✅ |
| **pynput** | Latest | LGPL-3.0 | ✅ (dynamic link) | ✅ |
| **psutil** | Latest | BSD-3 | ✅ | ✅ |
| **watchdog** | Latest | Apache-2.0 | ✅ | ✅ |
| **Playwright** | Latest | Apache-2.0 | ✅ | ✅ |
| **ffmpeg** | Latest | GPL-3.0* | ⚠️ See note | ✅ |
| **OpenCV** | Latest | Apache-2.0 | ✅ | ✅ |
| **pydantic** | v2 | MIT | ✅ | ✅ |
| **PyYAML** | Latest | MIT | ✅ | ✅ |
| **loguru** | Latest | MIT | ✅ | ✅ |
| **rich** | Latest | MIT | ✅ | ✅ |
| **pytest** | Latest | MIT | ✅ | ✅ |

*ffmpeg GPL-3.0: Use system ffmpeg (Windows Store / winget) to avoid linking GPL code into our binary. Our Python wrapper calls ffmpeg CLI — permitted.

### C.2 Model Licences (Critical)

| Model | Licence | Commercial Use | Attribution | Redistribution | Notes |
|-------|---------|----------------|-------------|----------------|-------|
| **Llama-3.1-8B-Instruct** | **Meta Llama 3.1 Community License** | ✅ <700M MAU | Required | ✅ With licence | **Not Apache-2.0/MIT**. Personal use ✅ |
| **Qwen2.5-7B/3B-Instruct** | **Apache-2.0** | ✅ Unrestricted | Required | ✅ | Preferred alternative |
| **DeepSeek-R1-Distill-Qwen** | **MIT** | ✅ Unrestricted | Required | ✅ | Reasoning specialist |
| **Phi-3.5-mini** | **MIT** | ✅ Unrestricted | Required | ✅ | Microsoft |
| **Gemma-2-2B/9B** | **Gemma Terms** | ✅ Commercial | Required | ✅ | Google |
| **nomic-embed-text-v1.5** | **Apache-2.0** | ✅ Unrestricted | Required | ✅ | Embeddings |
| **Piper Voices (lessac, etc.)** | **MIT / CC-BY-4.0** | ✅ | Required | ✅ | TTS |
| **openWakeWord Models** | **Apache-2.0** | ✅ | Required | ✅ | Wake word |
| **Whisper (base/small/medium)** | **MIT** | ✅ | Required | ✅ | ASR |

**Decision**: 
- **Primary**: Llama-3.1-8B (Community License — acceptable for personal use)
- **Fallback/Alternative**: Qwen2.5-3B/7B (Apache-2.0 — fewer restrictions)
- **All models**: Download from official Hugging Face repos; verify SHA256

---

## D. Dependency Installation Sequence

### D.1 Prerequisites (No Installation Yet — For Approval)

```powershell
# 1. Python 3.12 via uv (managed, no system pollution)
# uv install: winget install astral-sh.uv  OR  pipx install uv

# 2. Git (already present: 2.54.0)

# 3. ffmpeg (system, for media pipeline)
# winget install Gyan.FFmpeg.Full  OR  choco install ffmpeg-full

# 4. CUDA Toolkit (ONLY if building llama-cpp-python from source)
# Current: Prefer pre-built wheels with CUDA 12.x support
# Verify: nvcc --version (if missing, wheels may still work)

# 5. Visual Studio Build Tools 2022 (C++ workload)
# ONLY if a dependency fails to install via wheel
# winget install Microsoft.VisualStudio.2022.BuildTools --override "--add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"
```

### D.2 Python Environment & Core Packages (Phase 0 Execution)

```bash
# 1. Create Python 3.12 virtual environment
uv python install 3.12
cd C:\Users\khura\Projects\Sir-Kit
uv venv --python 3.12 .venv

# 2. Upgrade pip/setuptools
uv pip install --upgrade pip setuptools wheel

# 3. Core dependencies (no ML yet — config, logging, utils)
uv pip install \
    pydantic>=2.8 \
    pydantic-settings>=2.3 \
    pyyaml>=6.0 \
    python-dotenv>=1.0 \
    loguru>=0.7 \
    rich>=13.7 \
    anyio>=4.4 \
    tenacity>=8.3

# 4. Audio I/O (PortAudio via sounddevice)
uv pip install sounddevice>=0.4.7 numpy>=1.26 scipy>=1.13

# 5. Windows automation
uv pip install pywin32>=308 uiautomation>=2.0 pynput>=1.7 psutil>=5.9 watchdog>=4.0

# 6. Database & memory
uv pip install chromadb>=0.5 sqlite-utils>=3.37

# 7. Browser automation
uv pip install playwright>=1.44

# 8. Testing
uv pip install pytest>=8.2 pytest-asyncio>=0.23 hypothesis>=6.98
```

### D.3 ML Dependencies (Phase 1 — After GPU Verification)

```bash
# Install in order; each verifies CUDA compatibility

# 1. llama-cpp-python (prefer CUDA 12 wheel)
uv pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cu122

# 2. faster-whisper (CTranslate2 with CUDA)
uv pip install faster-whisper>=1.1

# 3. Piper TTS (ONNX Runtime with CUDA EP)
uv pip install piper-tts>=1.2 onnxruntime-gpu>=1.18

# 4. openWakeWord (TensorFlow Lite — CPU only)
uv pip install openwakeword>=0.5 tflite-runtime>=2.14

# 5. Silero VAD (ONNX — CPU)
uv pip install onnxruntime>=1.18  # silero-vad loads model directly
```

**Note**: Each ML package install will be approved separately after GPU/CUDA verification.

---

## E. Disk-Space Allocation Plan

### E.1 Directory Structure (Incremental)

```
D:\Sir-Kit\                          # Primary data drive (99 GB free)
├── models\                          # ~12-15 GB target
│   ├── llm\
│   │   ├── llama-3.1-8b-instruct-q4_k_m.gguf      (4.7 GB)
│   │   └── qwen2.5-3b-instruct-q4_k_m.gguf        (1.9 GB)
│   ├── embeddings\
│   │   └── nomic-embed-text-v1.5-q4_k_m.gguf      (0.5 GB)
│   ├── asr\
│   │   └── small.en\                              (0.5 GB)
│   ├── tts\
│   │   └── en_US-lessac-medium.onnx               (0.05 GB)
│   └── wakeword\
│       └── hey_jarvis.tflite                      (0.02 GB)
├── data\
│   ├── memory\                      # ChromaDB + SQLite
│   │   └── chromadb\                # Grows with usage (start <1 GB)
│   ├── logs\                        # Rotating JSON logs (30 days, ~0.5 GB)
│   └── recordings\                  # Opt-in audio (user-controlled)
└── cache\                           # Temp files (moved to E: if needed)

E:\Sir-Kit\                          # Volatile cache drive (21 GB free)
├── cache\
│   ├── video\                       # ffmpeg temp clips (auto-clean)
│   └── browser\                     # Playwright profiles
```

### E.2 Allocation Rules

| Rule | Enforcement |
|------|-------------|
| **No model downloads without approval** | `scripts/download_models.py` requires interactive confirmation per model |
| **Models outside Git** | `.gitignore` includes `models/`, `data/`, `*.gguf`, `*.onnx`, `*.tflite` |
| **ChromaDB on D:** | Persistent; monitored for growth |
| **Volatile cache on E:** | Auto-clean on startup; max 10 GB |
| **Total commit threshold** | Pause downloads if D: < 15 GB free or E: < 5 GB free |

---

## F. Python 3.12 Environment Setup Plan

### F.1 Why Python 3.12 (Not 3.14)

| Issue | Python 3.14 | Python 3.12 |
|-------|-------------|-------------|
| **llama-cpp-python wheels** | Not yet published | ✅ CUDA 11/12 wheels |
| **faster-whisper / CTranslate2** | No wheels | ✅ Stable |
| **Piper / ONNX Runtime** | No GPU wheels | ✅ CUDA EP wheels |
| **TensorFlow / TFLite** | No support | ✅ 2.15+ |
| **PyTorch (if needed)** | No wheels | ✅ CUDA 11/12 |
| **Ecosystem maturity** | Bleeding edge | ✅ LTS until 2028 |

### F.2 Environment Structure

```
C:\Users\khura\Projects\Sir-Kit\
├── .venv/                          # uv-managed, Python 3.12
│   ├── Scripts/activate.ps1
│   └── Lib/site-packages/
├── pyproject.toml                  # Declared dependencies
├── uv.lock                         # Locked versions
├── config/
│   ├── default.yaml                # Committed
│   ├── local.yaml                  # Gitignored (machine-specific)
│   └── secrets.yaml                # Gitignored (encrypted)
├── src/sirkit/                     # Source package
└── tests/
```

### F.3 Activation & Usage

```powershell
# Per-session
cd C:\Users\khura\Projects\Sir-Kit
.venv\Scripts\Activate.ps1

# Or via uv run (no activation needed)
uv run python -m sirkit
uv run pytest
```

---

## G. GPU Compatibility & Benchmarking Plan

### G.1 Verification Steps (Phase 0 Execution)

| Check | Command | Success Criteria |
|-------|---------|------------------|
| **NVIDIA Driver** | `nvidia-smi` | Driver ≥ 525 (CUDA 12.x), GPU visible |
| **CUDA Runtime** | `nvcc --version` | 12.x (optional; wheels may bundle) |
| **cuDNN** | `python -c "import ctypes; ctypes.CDLL('cudnn.dll')"` | Loads without error |
| **PyTorch CUDA** | `uv run python -c "import torch; print(torch.cuda.is_available(), torch.version.cuda)"` | True, 12.x |
| **llama.cpp GPU** | `uv run python -c "from llama_cpp import Llama; llm=Llama(model_path='tiny.gguf', n_gpu_layers=1); print('GPU offload OK')"` | No error, layers on GPU |
| **faster-whisper GPU** | `uv run python -c "from faster_whisper import WhisperModel; m=WhisperModel('tiny.en', device='cuda', compute_type='int8_float16'); print('ASR GPU OK')"` | Loads on CUDA |
| **Piper ONNX CUDA EP** | `uv run python -c "import onnxruntime as ort; print('CUDAExecutionProvider' in ort.get_available_providers())"` | True |
| **NVENC** | `ffmpeg -encoders | findstr nvenc` | `h264_nvenc`, `hevc_nvenc` listed |

### G.2 Benchmarking Protocol (Phase 1)

| Benchmark | Model | Config | Metrics |
|-----------|-------|--------|---------|
| **LLM Throughput** | Llama-3.1-8B Q4_K_M | `n_gpu_layers=30`, `n_batch=512`, `n_ctx=8192` | tok/s (prompt + generation), VRAM, RAM |
| **LLM Throughput** | Qwen2.5-3B Q4_K_M | `n_gpu_layers=999` (full) | tok/s, VRAM, RAM |
| **ASR Latency** | faster-whisper `small.en` | `device=cuda`, `compute_type=int8_float16`, beam=5 | RTF (real-time factor), VRAM |
| **TTS Latency** | Piper `lessac-medium` | ONNX CUDA EP | ms/char, first-chunk latency |
| **Wake Word** | openWakeWord `hey_jarvis` | TFLite CPU | ms/frame, false positives/hour |
| **VAD** | Silero v5 | ONNX CPU | ms/frame, accuracy |

**Results recorded in**: `docs/benchmarks/gpu_benchmark_<date>.md`

---

## H. Security & Permission Architecture

### H.1 Threat Model (Revised)

| Asset | Threat | Mitigation |
|-------|--------|------------|
| **Microphone audio** | Exfiltration | In-process only; no network in voice path |
| **Conversation memory** | Local access | SQLite WAL + ChromaDB; optional SQLCipher later |
| **Secrets (API keys)** | Leakage | `config/secrets.yaml` encrypted (age/rage); never in Git |
| **Arbitrary command exec** | LLM injection | **No `eval`/`exec`**; tool schema validation; approval gate |
| **Privilege escalation** | Malicious skill | Skills run in user context; **no elevated helper in Phase 0** |
| **Model supply chain** | Backdoored weights | Verify SHA256; download from official HF only |
| **Browser automation** | Credential theft | Isolated Playwright profiles; no persistent cookies by default |

### H.2 Permission Gate (Core Security Control)

```
┌─────────────────────────────────────────────────────────────────┐
│                    ACTION ROUTER / PERMISSION GATE              │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Every skill action passes through:                             │
│                                                                 │
│  1. CLASSIFY: Read-only / Destructive / Consequential / Admin  │
│  2. CHECK POLICY:                                               │
│     - Read-only (list files, get window title) → ALLOW          │
│     - Non-destructive write (create file, focus window) → ALLOW │
│     - Destructive (delete, terminate process) → REQUIRE APPROVAL│
│     - Consequential (send message, publish, install) → APPROVAL │
│     - Admin (service, registry HKLM, drivers) → ELEVATION + APRO│
│  3. AUDIT LOG: SQLite (timestamp, action, target, result, user)│
│  4. EXECUTE or PROMPT USER                                      │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### H.3 Approval Policy (Default, Configurable)

| Action Category | Examples | Default | User Can Change |
|-----------------|----------|---------|-----------------|
| **Read/Inspect** | List dir, get window info, read file | ✅ Allow | Yes |
| **Non-Destructive Write** | Create file, move window, launch app | ✅ Allow | Yes |
| **Destructive** | Delete file/folder, kill process | ❌ Require approval | Yes |
| **Consequential** | Send email/message, post, publish YT | ❌ Require approval | Yes |
| **System Change** | Install software, modify settings | ❌ Require approval | Yes |
| **Admin** | Service control, HKLM, drivers | ❌ Elevation + approval | No (architectural) |

### H.4 Audit Log Schema

```sql
CREATE TABLE audit_log (
    id INTEGER PRIMARY KEY,
    timestamp TEXT NOT NULL,           -- ISO8601 UTC
    action TEXT NOT NULL,              -- e.g., "file.delete"
    target TEXT NOT NULL,              -- e.g., "C:\Users\khura\test.txt"
    skill TEXT,                        -- originating skill
    result TEXT NOT NULL,              -- "allowed" | "denied" | "approved" | "failed"
    user_confirmed BOOLEAN,            -- true if user approved
    error TEXT,                        -- error message if failed
    context TEXT                       -- JSON context (params, etc.)
);
```

---

## I. Phase 0 Acceptance Checklist

### I.1 Environment Verification (Must Pass Before Phase 1)

| # | Check | Command / Method | Pass Criteria |
|---|-------|------------------|---------------|
| 1 | **Python 3.12 venv** | `uv run python --version` | 3.12.x |
| 2 | **Core deps import** | `uv run python -c "import pydantic, yaml, loguru, rich, anyio, tenacity"` | No error |
| 3 | **Audio I/O** | `uv run python -c "import sounddevice; print(sounddevice.query_devices())"` | Lists devices |
| 4 | **Windows automation** | `uv run python -c "import uiautomation, pywin32, pynput, psutil, watchdog"` | No error |
| 5 | **Database** | `uv run python -c "import chromadb, sqlite3; print('OK')"` | No error |
| 6 | **Browser** | `uv run python -c "import playwright; print('OK')"` | No error |
| 7 | **Testing** | `uv run pytest --collect-only` | Discovers tests |
| 8 | **Config system** | `uv run python -c "from sirkit.config import load_config; print(load_config())"` | Loads default.yaml |
| 9 | **Directory structure** | `Test-Path D:\Sir-Kit\models, D:\Sir-Kit\data, E:\Sir-Kit\cache` | All exist |
| 10 | **Git ignore** | `git check-ignore models/ data/ *.gguf *.onnx *.tflite` | All ignored |

### I.2 GPU/CUDA Verification (Gate for ML Dependencies)

| # | Check | Command | Pass Criteria |
|---|-------|---------|---------------|
| 11 | **nvidia-smi** | `nvidia-smi` | Driver ≥ 525, GPU 0: RTX 3050 |
| 12 | **CUDA runtime** | `nvcc --version` OR wheel compatibility | 12.x or wheels load |
| 13 | **cuDNN accessible** | `python -c "import ctypes; ctypes.CDLL('cudnn.dll')"` | No OSError |
| 14 | **PyTorch CUDA** | `uv run python -c "import torch; assert torch.cuda.is_available()"` | True |

**Only after 11–14 pass**: Approve ML dependency installation (llama-cpp-python, faster-whisper, piper-tts, openwakeword).

### I.3 Benchmarking Baseline (Phase 1 Entry Criteria)

| # | Benchmark | Target (Minimum Viable) |
|---|-----------|-------------------------|
| 15 | **Llama-3.1-8B Q4_K_M** (30 GPU layers) | ≥ 15 tok/s generation |
| 16 | **Qwen2.5-3B Q4_K_M** (full GPU) | ≥ 40 tok/s generation |
| 17 | **faster-whisper small.en** (CUDA int8) | RTF ≤ 0.4 (2.5x realtime) |
| 18 | **Piper lessac-medium** (ONNX CUDA) | ≤ 10 ms/char |
| 19 | **openWakeWord** (TFLite CPU) | ≤ 10 ms/frame, <2 FP/hour |
| 20 | **Silero VAD** (ONNX CPU) | ≤ 2 ms/frame |

### I.4 Architecture Deliverables (Completed in Phase 0)

| # | Deliverable | Status |
|---|-------------|--------|
| 21 | **Revised architecture report** | ✅ This document |
| 22 | **Verified licence audit** | ✅ Section C |
| 23 | **Installation sequence** | ✅ Section D |
| 24 | **Disk allocation plan** | ✅ Section E |
| 25 | **Python 3.12 setup plan** | ✅ Section F |
| 26 | **GPU benchmarking plan** | ✅ Section G |
| 27 | **Security/permission architecture** | ✅ Section H |
| 28 | **Phase 0 acceptance checklist** | ✅ This section |

---

## J. Phase 0 Execution Plan (Upon Approval)

### J.1 Step-by-Step (No Model Downloads)

```powershell
# 0. Prerequisites (manual, one-time)
winget install astral-sh.uv           # uv package manager
winget install Gyan.FFmpeg.Full       # ffmpeg (system)

# 1. Project setup
cd C:\Users\khura\Projects\Sir-Kit
uv python install 3.12
uv venv --python 3.12 .venv

# 2. Core dependencies (no ML)
uv pip install --upgrade pip setuptools wheel
uv pip install pydantic>=2.8 pydantic-settings>=2.3 pyyaml>=6.0 python-dotenv>=1.0 loguru>=0.7 rich>=13.7 anyio>=4.4 tenacity>=8.3
uv pip install sounddevice>=0.4.7 numpy>=1.26 scipy>=1.13
uv pip install pywin32>=308 uiautomation>=2.0 pynput>=1.7 psutil>=5.9 watchdog>=4.0
uv pip install chromadb>=0.5 sqlite-utils>=3.37
uv pip install playwright>=1.44
uv pip install pytest>=8.2 pytest-asyncio>=0.23 hypothesis>=6.98

# 3. Verify core imports (Checklist 1-10)
uv run python -c "import pydantic, yaml, loguru, rich, anyio, tenacity, sounddevice, numpy, scipy, uiautomation, pywin32, pynput, psutil, watchdog, chromadb, sqlite3, playwright, pytest; print('ALL CORE DEPS OK')"

# 4. Create directory structure
New-Item -ItemType Directory -Force -Path D:\Sir-Kit\models, D:\Sir-Kit\data\memory, D:\Sir-Kit\data\logs, D:\Sir-Kit\data\recordings, E:\Sir-Kit\cache\video, E:\Sir-Kit\cache\browser

# 5. Initialize config
# config/default.yaml created from template (see below)

# 6. GPU verification (Checklist 11-14)
nvidia-smi
nvcc --version 2>$null || echo "nvcc not in PATH (wheels may still work)"
uv run python -c "import ctypes; ctypes.CDLL('cudnn.dll'); print('cuDNN OK')"
uv run python -c "import torch; print(f'CUDA: {torch.cuda.is_available()}, Ver: {torch.version.cuda}')"

# 7. Run acceptance checklist
# If all pass → Phase 1 approved
```

### J.2 Config Template (`config/default.yaml`)

```yaml
app:
  name: "Sir-Kit"
  version: "0.1.0"
  data_dir: "D:/Sir-Kit/data"
  models_dir: "D:/Sir-Kit/models"
  cache_dir: "E:/Sir-Kit/cache"

audio:
  sample_rate_in: 48000
  sample_rate_vad: 16000
  sample_rate_tts: 22050
  block_size: 480
  input_device: null
  output_device: null

voice:
  vad:
    threshold: 0.5
    min_speech_ms: 250
    min_silence_ms: 100
  wakeword:
    model: "hey_jarvis.tflite"
    sensitivity: 0.5
    confirmation_count: 2
    confirmation_window_s: 3
    cooldown_s: 2
  asr:
    model: "small.en"
    device: "cuda"
    compute_type: "int8_float16"
    beam_size: 5
    vad_filter: true
  tts:
    model: "en_US-lessac-medium.onnx"
    length_scale: 1.0
    stream_chunk_chars: 120

llm:
  primary:
    model: "llama-3.1-8b-instruct-q4_k_m.gguf"
    n_gpu_layers: 30
    n_ctx: 8192
    n_batch: 512
    temperature: 0.7
    top_p: 0.95
  fallback:
    model: "qwen2.5-3b-instruct-q4_k_m.gguf"
    n_gpu_layers: 999

memory:
  chroma:
    persist_dir: "D:/Sir-Kit/data/memory/chromadb"
    collection: "conversations"
  episodic_retention_days: 365

windows:
  approval_required:
    - file_delete
    - send_message
    - install_software
    - system_setting
    - browser_submit
    - youtube_publish

security:
  audit_log: "D:/Sir-Kit/data/logs/audit.sqlite3"
  encrypt_secrets: true
```

---

## K. Financial & Licensing Compliance Summary

| Requirement | Status | Evidence |
|-------------|--------|----------|
| **Zero subscriptions** | ✅ | All deps open-source |
| **Zero paid APIs** | ✅ | Local inference only |
| **Zero mandatory cloud** | ✅ | Offline-first architecture |
| **Zero paid hosting** | ✅ | Local execution |
| **Zero paid databases** | ✅ | SQLite + ChromaDB (local) |
| **Zero premium software** | ✅ | VS Code, uv, Git, Python — all free |
| **No trial dependencies** | ✅ | All licences perpetual |
| **No hidden recurring charges** | ✅ | Verified per-library |
| **Llama 3.1 licence acknowledged** | ✅ | Meta Community License (personal use OK) |
| **Model weights outside Git** | ✅ | `.gitignore` enforced |
| **Secrets encrypted, not in Git** | ✅ | `config/secrets.yaml` (age/rage) |

---

## ✅ FINAL STATUS — PHASE 0 REVISED

| Item | Status |
|------|--------|
| Environment inspection | ✅ Complete |
| Hardware verification (CPU AVX2 only) | ✅ Corrected |
| Technology stack validation (all free) | ✅ Complete |
| Model licence audit (Llama = Community License) | ✅ Corrected |
| Vector DB simplified (ChromaDB only) | ✅ Corrected |
| Voice latency (no aggregate promise) | ✅ Corrected |
| Dashboard deferred (WinUI 3 future) | ✅ Corrected |
| Message bus (asyncio first) | ✅ Corrected |
| Build tools (conditional) | ✅ Corrected |
| Memory (Windows virtual only) | ✅ Corrected |
| Storage (incremental, approval-gated) | ✅ Corrected |
| YouTube (optional, non-core) | ✅ Corrected |
| Python 3.12 environment plan | ✅ Ready |
| GPU benchmarking plan | ✅ Ready |
| Security/permission architecture | ✅ Complete |
| Phase 0 acceptance checklist | ✅ Defined |

---

**AWAITING OWNER APPROVAL TO EXECUTE PHASE 0 IMPLEMENTATION STEPS.**

Upon approval, I will execute the step-by-step plan in Section J.1, verifying each acceptance criterion in Section I before proceeding to Phase 1.