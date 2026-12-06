# SIR-KIT Architecture Proposal
## JARVIS-Inspired Personal AI Assistant

---

## 1. Environment Assessment

### 1.1 Hardware Specification

| Component | Specification | Assessment |
|-----------|---------------|------------|
| **CPU** | 13th Gen Intel Core i5-13420H (8C/12T, 2.1 GHz base) | ✅ Excellent for inference; supports AVX2, AVX-512, Intel AMX |
| **RAM** | 16 GB DDR5-5600 (SK Hynix) | ⚠️ Adequate for 7B-8B quantized models; tight for 13B+ |
| **GPU (dGPU)** | NVIDIA RTX 3050 6GB Laptop (4 GB VRAM usable) | ⚠️ Limited VRAM; supports CUDA 12, FP16, BF16; **not** enough for >7B models fully on GPU |
| **GPU (iGPU)** | Intel UHD Graphics (2 GB shared) | ✅ Can offload video encode/decode via QuickSync |
| **Storage** | 512 GB NVMe SSD (WD SN740) | ✅ Fast; ~165 GB free across partitions |
| **OS** | Windows 10 Home 22H2 (Build 26100.1) | ✅ Supports WSL2, Hyper-V, WinUI 3, WinAppSDK |

### 1.2 Software Environment

| Tool | Version | Notes |
|------|---------|-------|
| Python | 3.14.6 (64-bit) | Bleeding edge; may need 3.11/3.12 for some ML libs |
| Git | 2.54.0 | ✅ Current |
| Visual Studio | Not detected | Need Build Tools 2022 for C++ extensions |
| CUDA | Unknown | Check `nvcc --version` |
| WSL2 | Likely available | Recommended for Linux-native tooling |

### 1.3 Storage Allocation (Current Free Space)

| Drive | Label | Free Space | Recommended Use |
|-------|-------|------------|-----------------|
| **C:** | OS (Acer) | 45 GB | System, Python env, small models |
| **D:** | New Volume | 99 GB | **Primary: Models, datasets, logs, checkpoints** |
| **E:** | New Volume | 21 GB | Temp, cache, browser profiles |

---

## 2. Recommended Technology Stack

### 2.1 Core Runtime

| Layer | Technology | Rationale |
|-------|------------|-----------|
| **Orchestration** | Python 3.11+ (venv/conda) | Mature ML ecosystem; async support |
| **Async Runtime** | `asyncio` + `anyio` | Structured concurrency for voice + tasks |
| **IPC/Message Bus** | `ZeroMQ` or `NATS` (local) | Low-latency pub/sub between services |
| **Service Framework** | Custom lightweight supervisor | Avoid heavy frameworks; systemd-like on Windows via NSSM |

### 2.2 AI/ML Stack (Offline-First)

| Component | Library | Notes |
|-----------|---------|-------|
| **LLM Inference** | `llama.cpp` (GGUF) + `llama-cpp-python` | Best CPU/GPU offload; metal/cuda/vulkan backends |
| **Alternative** | `llamafile` / `llama.cpp` server | Single-file distribution; OpenAI-compatible API |
| **Embeddings** | `sentence-transformers` (ONNX) or `llama.cpp` embeddings | Local vector search |
| **Vector DB** | `chromadb` (local) or `sqlite-vec` | Lightweight; no Docker needed |
| **RAG/Retrieval** | `langchain` (minimal) or custom | Keep dependency light |
| **Quantization** | GGUF (Q4_K_M, Q5_K_M, Q8_0) | Balance quality/size/speed |

### 2.3 Voice Processing

| Component | Library | Notes |
|-----------|---------|-------|
| **Wake Word** | `openWakeWord` (TensorFlow Lite) or `Porcupine` (Picovoice) | `openWakeWord` = free, offline, customizable |
| **ASR (STT)** | `faster-whisper` (CTranslate2) | 5-10x faster than original; CPU/GPU; supports `tiny`→`large-v3` |
| **TTS** | `piper` (ONNX) or `coqui-tts` | `piper` = very fast, low RAM, many voices; `coqui` = higher quality |
| **VAD** | `silero-vad` (ONNX) | Best-in-class, tiny, runs on CPU |
| **Audio I/O** | `sounddevice` (PortAudio) or `pyaudio` | Low-latency streaming |

### 2.4 Windows Automation & Control

| Capability | Technology | Notes |
|------------|------------|-------|
| **UI Automation** | `uiautomation` (Microsoft UIA) | Native COM; best for Win32/WinUI3/UWP |
| **Window Management** | `pywin32` + `win32gui`/`win32con` | HWND manipulation, foreground, enum |
| **Input Injection** | `pynput` or `SendInput` via `ctypes` | Keyboard/mouse synthesis |
| **Process/Service Mgmt** | `psutil` + `wmi` | Cross-platform process inspection |
| **File System Watch** | `watchdog` or `ReadDirectoryChangesW` | Real-time file events |
| **Registry/Config** | `winreg` | Windows settings |
| **PowerShell Bridge** | `subprocess` + `powershell -Command` | Admin tasks, winget, scheduled tasks |

### 2.5 Browser Automation

| Approach | Technology | Notes |
|----------|------------|-------|
| **Primary** | `playwright` (Chromium/Firefox/WebKit) | Best reliability; CDP support; headless/headed |
| **Alternative** | `selenium` + `undetected-chromedriver` | If Playwright fails on specific sites |
| **Extension** | Manifest V3 Chrome Extension | For DOM access without full automation |

### 2.6 Desktop Dashboard (Futuristic UI)

| Layer | Technology | Notes |
|-------|------------|-------|
| **Framework** | **WinUI 3 / Windows App SDK** (via `pywinrt` or C#) | Native, fluent, hardware-accelerated |
| **Alternative (Python)** | `dearpygui` (ImGui) or `flet` (Flutter) | Faster Python iteration; `dearpygui` = GPU-accelerated |
| **Visualization** | `plotly` / `vispy` / custom shaders | Real-time audio viz, system metrics |
| **Packaging** | `msix` (Windows App SDK) or `pyinstaller` + Inno Setup | Store-ready or standalone |

### 2.7 Long-Term Memory & Knowledge

| Component | Technology |
|-----------|------------|
| **Episodic Memory** | `sqlite-vec` + `chromadb` (local vectors) |
| **Semantic Memory** | `graphiti` or custom knowledge graph (NetworkX + SQLite) |
| **Procedural Memory** | JSON/YAML task templates + execution logs |
| **Summarization** | Local LLM (periodic batch) |

### 2.8 Video & YouTube Pipeline

| Stage | Tool |
|-------|------|
| **Clipping** | `ffmpeg` (GPU: NVENC/QuickSync) + `moviepy` |
| **Transcription** | `faster-whisper` (reuse ASR) |
| **Metadata/Thumbnails** | `PIL` + `yt-dlp` (for upload prep) |
| **Scheduling** | Windows Task Scheduler or `apscheduler` |
| **Upload** | YouTube Data API v3 (OAuth, approval-gated) |

---

## 3. Local AI Model Recommendations

### 3.1 Model Selection for 6GB VRAM + 16GB RAM

| Role | Model | Quant | Size | VRAM/RAM | Speed (tk/s) | Quality |
|------|-------|-------|------|----------|--------------|---------|
| **Primary Chat** | **Llama-3.1-8B-Instruct** | Q4_K_M | 4.7 GB | 6 GB (GPU) + 2 GB (CPU) | ~25-35 | ★★★★☆ |
| **Alternative** | **Qwen2.5-7B-Instruct** | Q4_K_M | 4.2 GB | 5.5 GB | ~30-40 | ★★★★☆ |
| **Reasoning** | **DeepSeek-R1-Distill-Qwen-7B** | Q4_K_M | 4.2 GB | 5.5 GB | ~20-30 | ★★★★★ |
| **Coding** | **CodeQwen1.5-7B** | Q4_K_M | 4.2 GB | 5.5 GB | ~30-40 | ★★★★☆ |
| **Small/Fast** | **Phi-3.5-mini-Instruct** | Q4_K_M | 2.2 GB | 3 GB | ~60-80 | ★★★☆☆ |
| **Embeddings** | **nomic-embed-text-v1.5** | Q4_K_M | 0.5 GB | CPU only | N/A | ★★★★☆ |
| **Wake Word** | openWakeWord (hey_jarvis) | TFLite | ~20 MB | CPU | Real-time | ★★★★☆ |
| **ASR** | faster-whisper `base.en` | CTranslate2 | 142 MB | CPU/GPU | ~5x realtime | ★★★★☆ |
| **ASR (accurate)** | faster-whisper `small.en` | CTranslate2 | 466 MB | CPU/GPU | ~3x realtime | ★★★★★ |
| **TTS** | Piper `en_US-lessac-medium` | ONNX | 45 MB | CPU | ~50x realtime | ★★★★☆ |

### 3.2 Model Storage Layout (on D:\)

```
D:\Sir-Kit\models\
├── llm\
│   ├── llama-3.1-8b-instruct-q4_k_m.gguf
│   ├── qwen2.5-7b-instruct-q4_k_m.gguf
│   └── phi-3.5-mini-instruct-q4_k_m.gguf
├── embeddings\
│   └── nomic-embed-text-v1.5-q4_k_m.gguf
├── asr\
│   ├── base.en\
│   └── small.en\
├── tts\
│   └── en_US-lessac-medium.onnx
└── wakeword\
    └── hey_jarvis.tflite
```

**Estimated model storage: ~12-15 GB**

---

## 4. Voice Processing Architecture

### 4.1 Pipeline Overview

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  Microphone │────▶│    VAD      │────▶│ Wake Word   │────▶│   ASR       │
│  (48kHz)    │     │ (Silero)    │     │ (openWake)  │     │(faster-whisp)│
└─────────────┘     └─────────────┘     └─────────────┘     └──────┬──────┘
                                                                    │
                    ┌─────────────┐     ┌─────────────┐            │
                    │   TTS       │◀────│   LLM       │◀───────────┘
                    │  (Piper)    │     │ (llama.cpp) │
                    └──────┬──────┘     └─────────────┘
                           │
                    ┌──────▼──────┐
                    │  Speaker    │
                    └─────────────┘
```

### 4.2 Component Details

#### Wake Word Detection (`openWakeWord`)
- **Model**: Custom "Hey JARVIS" + "Hey Sir-Kit" (transfer learning from `hey_jarvis`)
- **Inference**: TensorFlow Lite on CPU (~5ms/frame)
- **Audio**: 16kHz mono, 1280-sample frames (80ms)
- **Sensitivity**: Tunable threshold (default 0.5); two-stage verification
- **False positive mitigation**: Require 2 detections within 3s; cooldown 2s

#### VAD (Voice Activity Detection)
- **Model**: Silero VAD v5 (ONNX, ~1MB)
- **Operation**: Runs continuously on audio stream
- **Output**: Speech probability per 32ms frame
- **Integration**: Gates wake word + ASR; reduces false triggers

#### ASR (faster-whisper)
- **Models**: `base.en` (real-time) ↔ `small.en` (high accuracy)
- **Backend**: CTranslate2 with CUDA (GPU) or CPU (int8)
- **Streaming**: Chunked inference (5s windows, 1s overlap)
- **Language**: English primary; auto-detect for multilingual
- **Punctuation**: Enabled via model; post-process for readability

#### TTS (Piper)
- **Voice**: `en_US-lessac-medium` (natural, 22kHz)
- **Backend**: ONNX Runtime (CPU, ~5ms/char)
- **Streaming**: Chunked synthesis → audio queue → playback
- **SSML-lite**: Support for `<break>`, `<emphasis>`, rate/pitch

### 4.3 Audio I/O Architecture

```python
# High-level async audio pipeline
class AudioPipeline:
    input_stream: sounddevice.InputStream(48000, 1, dtype='int16')
    resampler: 48000 → 16000 (VAD/wake/ASR)
    output_stream: sounddevice.OutputStream(22050, 1, dtype='int16')  # Piper
    vad: SileroVAD()
    wakeword: OpenWakeWord()
    asr: FasterWhisper()
    tts: PiperTTS()
```

**Latency Budget (target < 800ms end-to-end):**
- Audio capture: ~20ms
- VAD + Wake: ~30ms
- ASR (base.en): ~300-500ms
- LLM (8B Q4_K_M): ~200-400ms (first token)
- TTS (first chunk): ~50ms
- Playback start: ~20ms

---

## 5. Windows Automation Architecture

### 5.1 Capability Matrix

| Capability | API | Privilege | Reliability |
|------------|-----|-----------|-------------|
| Enumerate windows | UIA / `EnumWindows` | User | ★★★★★ |
| Read/write text | UIA `TextPattern` / `ValuePattern` | User | ★★★★☆ |
| Click/button press | UIA `InvokePattern` / `SendInput` | User | ★★★★★ |
| Global hotkeys | `RegisterHotKey` | User | ★★★★★ |
| File ops | `SHFileOperation` / `IFileOperation` | User | ★★★★★ |
| Process control | `psutil` / `OpenProcess` | User/Admin* | ★★★★☆ |
| Registry | `winreg` | User/Admin* | ★★★★★ |
| Network | `netsh` / PowerShell | Admin | ★★★★☆ |
| Audio session | `IAudioSessionManager2` | User | ★★★★☆ |

*Admin required for system processes, HKLM, service control.

### 5.2 Service Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Windows Automation Service               │
│  (Runs as user; optional elevated helper via UAC prompt)    │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │  UIA        │  │  Input      │  │  System             │  │
│  │  Controller │  │  Injector   │  │  Manager            │  │
│  └──────┬──────┘  └──────┬──────┘  └──────────┬──────────┘  │
│         │                │                     │             │
│  ┌──────▼────────────────▼─────────────────────▼──────────┐  │
│  │              Action Router / Permission Gate           │  │
│  │  • Approval required: file delete, send msg, install  │  │
│  │  • Audit log: all actions with timestamp + context    │  │
│  └────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### 5.3 Security Model

- **Default**: Read-only, non-destructive actions
- **Approval Required** (configurable):
  - File/folder deletion
  - Sending messages/emails
  - Installing software
  - System settings changes
  - Browser form submission
  - YouTube publishing
- **Audit Log**: SQLite DB with action, target, result, user confirmation
- **Elevation**: Separate elevated helper (signed) invoked via UAC for admin tasks

---

## 6. Project Folder Structure

```
Sir-Kit/
├── .github/
│   └── workflows/              # CI/CD (future)
├── .vscode/
│   └── settings.json
├── config/
│   ├── default.yaml            # Base configuration
│   ├── local.yaml              # Machine-specific (gitignored)
│   ├── secrets.yaml            # Encrypted secrets (gitignored)
│   └── schemas/                # JSON schemas for config validation
├── docs/
│   ├── architecture/
│   ├── api/
│   └── deployment/
├── scripts/
│   ├── setup/
│   │   ├── install_deps.ps1
│   │   ├── download_models.py
│   │   └── setup_venv.py
│   ├── maintenance/
│   └── dev/
├── src/
│   ├── sirkit/
│   │   ├── __init__.py
│   │   ├── __main__.py         # Entry point
│   │   ├── config.py           # Config loading/validation
│   │   ├── logging.py
│   │   ├── exceptions.py
│   │   │
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── bus.py          # Message bus (ZeroMQ/NATS)
│   │   │   ├── supervisor.py   # Process supervision
│   │   │   ├── plugins.py      # Plugin system
│   │   │   └── lifecycle.py    # Startup/shutdown
│   │   │
│   │   ├── voice/
│   │   │   ├── __init__.py
│   │   │   ├── pipeline.py     # Main voice pipeline
│   │   │   ├── audio_io.py     # sounddevice wrapper
│   │   │   ├── vad.py          # Silero VAD
│   │   │   ├── wakeword.py     # openWakeWord
│   │   │   ├── asr.py          # faster-whisper
│   │   │   └── tts.py          # Piper
│   │   │
│   │   ├── ai/
│   │   │   ├── __init__.py
│   │   │   ├── llm.py          # llama.cpp wrapper
│   │   │   ├── embeddings.py   # Embedding service
│   │   │   ├── memory/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── episodic.py # ChromaDB/SQLite-vec
│   │   │   │   ├── semantic.py # Knowledge graph
│   │   │   │   └── procedural.py # Task templates
│   │   │   └── rag.py          # Retrieval-augmented generation
│   │   │
│   │   ├── windows/
│   │   │   ├── __init__.py
│   │   │   ├── uia.py          # UI Automation wrapper
│   │   │   ├── input.py        # Input injection
│   │   │   ├── windows.py      # Window management
│   │   │   ├── processes.py    # Process control
│   │   │   ├── filesystem.py   # File ops + watchers
│   │   │   ├── registry.py
│   │   │   ├── audio_session.py
│   │   │   └── permissions.py  # Approval gate
│   │   │
│   │   ├── browser/
│   │   │   ├── __init__.py
│   │   │   ├── playwright.py   # Playwright wrapper
│   │   │   ├── dom.py          # DOM interaction helpers
│   │   │   └── extension/      # Chrome extension (Manifest V3)
│   │   │
│   │   ├── skills/
│   │   │   ├── __init__.py
│   │   │   ├── base.py         # Skill base class
│   │   │   ├── registry.py     # Skill discovery/loading
│   │   │   ├── system/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── app_control.py
│   │   │   │   ├── file_ops.py
│   │   │   │   ├── web_search.py
│   │   │   │   └── scheduler.py
│   │   │   ├── media/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── video_clip.py
│   │   │   │   └── youtube_upload.py
│   │   │   └── custom/         # User-defined skills
│   │   │
│   │   ├── dashboard/
│   │   │   ├── __init__.py
│   │   │   ├── app.py          # WinUI3/Flet/DearPyGui app
│   │   │   ├── widgets/
│   │   │   ├── state.py        # Reactive state management
│   │   │   └── theme.py
│   │   │
│   │   └── utils/
│   │       ├── __init__.py
│   │       ├── async_utils.py
│   │       ├── retry.py
│   │       └── validation.py
│   │
│   └── sirkit_cli/             # Optional CLI entry point
│
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── fixtures/
│   └── conftest.py
│
├── models/                     # Symlink to D:\Sir-Kit\models
├── data/                       # Runtime data (gitignored)
│   ├── memory/
│   │   ├── chromadb/
│   │   └── sqlite/
│   ├── logs/
│   ├── cache/
│   └── recordings/
│
├── dist/                       # Build output
├── packaging/
│   ├── msix/
│   ├── inno/
│   └── portable/
│
├── pyproject.toml
├── uv.lock / requirements.txt
├── README.md
├── LICENSE
├── .gitignore
├── .env.example
├── Makefile / justfile
└── ARCHITECTURE_PROPOSAL.md    # This file
```

---

## 7. Development Milestones

### Phase 0: Foundation (Weeks 1-2)
- [ ] Repository init, CI config, dev container
- [ ] Python 3.11/3.12 env + `uv` for dependency management
- [ ] Config system (Pydantic + YAML, secrets encryption)
- [ ] Logging, structured errors, message bus (ZeroMQ)
- [ ] Supervisor: start/stop/restart services, health checks
- [ ] Unit test framework (pytest + hypothesis)

### Phase 1: Voice Core (Weeks 3-5)
- [ ] Audio I/O pipeline (capture → resample → playback)
- [ ] Silero VAD integration (streaming)
- [ ] openWakeWord: "Hey JARVIS" + custom word training
- [ ] faster-whisper ASR (base.en → small.en)
- [ ] Piper TTS integration (streaming chunks)
- [ ] End-to-end latency optimization (<800ms)
- [ ] Voice activity UI (visualizer in dashboard)

### Phase 2: LLM & Memory (Weeks 6-8)
- [ ] llama.cpp server + Python client (OpenAI-compatible)
- [ ] Model manager (download, verify, switch, quantize)
- [ ] Embedding service (nomic-embed-text)
- [ ] ChromaDB + sqlite-vec for vector storage
- [ ] Episodic memory: conversation log + semantic search
- [ ] RAG pipeline: retrieve → rerank → generate
- [ ] Summarization job (periodic, background)

### Phase 3: Windows Automation (Weeks 9-11)
- [ ] UIA wrapper: element tree, patterns, text I/O
- [ ] Window manager: enum, focus, move, resize, state
- [ ] Input injector: keyboard, mouse, hotkeys
- [ ] Process manager: launch, monitor, terminate
- [ ] File watcher + safe file ops (trash, not delete)
- [ ] Permission gate + audit log
- [ ] Elevated helper (signed, UAC)

### Phase 4: Skills & Autonomy (Weeks 12-15)
- [ ] Skill framework: base class, registry, lifecycle
- [ ] Core skills: app control, file ops, web search, scheduler
- [ ] Task planner: LLM-driven multi-step decomposition
- [ ] Tool use / function calling (llama.cpp native)
- [ ] Approval workflows for consequential actions
- [ ] Error recovery & retry policies

### Phase 5: Browser Automation (Weeks 16-18)
- [ ] Playwright service (headless/headed)
- [ ] DOM interaction: click, type, extract, wait
- [ ] Auth management (cookies, sessions, 2FA)
- [ ] Chrome extension for passive DOM access
- [ ] Site-specific skills (YouTube, GitHub, etc.)

### Phase 6: Dashboard (Weeks 19-22)
- [ ] WinUI 3 app skeleton (C#) + Python bridge (named pipe)
- [ ] Real-time voice visualizer
- [ ] System metrics (CPU, GPU, RAM, network)
- [ ] Conversation history viewer
- [ ] Skill marketplace / config UI
- [ ] Theme engine (futuristic, JARVIS-inspired)
- [ ] Tray icon + global hotkey

### Phase 7: Media Pipeline (Weeks 23-25)
- [ ] Video clipper (ffmpeg + NVENC/QuickSync)
- [ ] Auto-transcribe + chapter generation
- [ ] Thumbnail generator
- [ ] YouTube upload (OAuth, resumable, scheduled)
- [ ] Approval gate for publishing

### Phase 8: Polish & Distribution (Weeks 26-28)
- [ ] MSIX packaging / portable build
- [ ] Auto-update framework
- [ ] Telemetry (opt-in, local-only)
- [ ] Documentation, tutorials
- [ ] Performance profiling & optimization
- [ ] Security audit

---

## 8. Estimated Storage Requirements

| Category | Size | Location |
|----------|------|----------|
| **Models (LLM + ASR + TTS + Wake + Embed)** | 12-15 GB | `D:\Sir-Kit\models\` |
| **Vector DB (ChromaDB, ~10k docs)** | 2-5 GB | `D:\Sir-Kit\data\memory\` |
| **Conversation Logs (SQLite, 1 year)** | 1-3 GB | `D:\Sir-Kit\data\memory\` |
| **Audio Recordings (opt-in, compressed)** | 5-20 GB | `D:\Sir-Kit\data\recordings\` |
| **Video Cache/Clips (temp)** | 10-50 GB | `E:\Sir-Kit\cache\video\` |
| **Browser Profiles (Playwright)** | 1-2 GB | `E:\Sir-Kit\cache\browser\` |
| **Logs (rotating, 30 days)** | 500 MB - 1 GB | `D:\Sir-Kit\data\logs\` |
| **Python Env + Deps** | 2-3 GB | `C:\Users\khura\.local\Sir-Kit\` |
| **Total (typical)** | **35-100 GB** | **Primarily D: & E:** |

**Recommendation**: Reserve **100 GB on D:** for models + data; use **E:** for volatile cache.

---

## 9. Potential Technical Limitations & Mitigations

| Limitation | Impact | Mitigation |
|------------|--------|------------|
| **6 GB VRAM** | Cannot fit >7B models fully on GPU | Use llama.cpp CPU offload (`-ngl 999`); prioritize Q4_K_M; use Phi-3.5-mini for speed |
| **16 GB RAM** | Tight for concurrent LLM + ASR + TTS + OS | Swap to D: (NVMe fast); unload unused models; quantize to Q3_K_M if needed |
| **Windows Home** | No Hyper-V / WSL2 by default | Enable WSL2 manually; use Docker Desktop for optional services |
| **Python 3.14** | Bleeding edge; some wheels unavailable | Create 3.12 venv via `uv python install 3.12` |
| **No Visual Studio** | Can't build C++ extensions | Install **Visual Studio Build Tools 2022** (C++ workload) |
| **Background execution** | Windows suspends background apps | Register as background task; use `powercfg /requestsoverride`; keep audio stream alive |
| **UAC/Elevation** | Admin tasks require prompt | Signed elevated helper; cache elevation for session |
| **Audio exclusivity** | Other apps steal microphone | WASAPI shared mode; duck other apps via `IAudioSessionControl` |
| **Browser anti-bot** | Playwright detected | Stealth plugins; residential proxies (future); human-like delays |
| **Model licensing** | Llama 3.1 = custom license | Use for personal/research; document compliance |
| **Single GPU** | CUDA contention (LLM vs NVENC) | Schedule video encoding when LLM idle; use QuickSync for encode |

---

## 10. Immediate Next Steps (Pre-Implementation)

1. **Install Visual Studio Build Tools 2022** (C++ CMake workload)
2. **Create Python 3.12 environment** via `uv`:
   ```bash
   uv python install 3.12
   uv venv --python 3.12 .venv
   ```
3. **Set up D:\Sir-Kit\models** and **E:\Sir-Kit\cache** directories
4. **Verify CUDA**: `nvcc --version` and `nvidia-smi`
5. **Test llama.cpp** with a tiny model (Phi-3.5-mini) to validate GPU offload
6. **Configure git** with user/signing key
7. **Create `config/local.yaml`** with paths, model selections, audio devices

---

## 11. Decision Points Requiring Your Input

| Decision | Options | Recommendation |
|----------|---------|----------------|
| **Primary LLM** | Llama-3.1-8B vs Qwen2.5-7B vs DeepSeek-R1-Distill | **Llama-3.1-8B** (best general; tool calling) |
| **Dashboard Tech** | WinUI 3 (C#) vs DearPyGui (Python) vs Flet | **WinUI 3** for native feel; Python bridge via named pipe |
| **Message Bus** | ZeroMQ vs NATS vs Redis (local) | **ZeroMQ** (no broker, low latency, Python native) |
| **Config Format** | YAML + Pydantic vs TOML + msgspec | **YAML + Pydantic v2** (rich validation) |
| **Packaging** | MSIX (Store) vs Portable (Inno) vs Both | **Both**: Portable for dev, MSIX for distribution |
| **Wake Word Training** | openWakeWord (free) vs Porcupine (paid, better) | **openWakeWord** first; upgrade if false positives high |
| **ASR Model** | base.en (speed) vs small.en (accuracy) | **small.en** on GPU; base.en fallback |

---

*This proposal is ready for your review. Please approve or request modifications before implementation begins.*