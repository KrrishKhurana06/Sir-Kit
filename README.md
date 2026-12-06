# Sir-Kit

**JARVIS-Inspired Personal AI Assistant**

Sir-Kit is a local-first, privacy-focused personal AI assistant inspired by JARVIS from Iron Man. It provides natural voice conversations, Windows system control, and autonomous task execution — all running locally on your hardware.

---

## ✨ Features Implemented

| Feature | Status | Description |
|---------|--------|-------------|
| **Voice Conversation** | ✅ Complete | Natural speech-to-text and text-to-speech |
| **Wake Word Detection** | ✅ Complete | "Hey Rhasspy" hands-free activation |
| **Speech Recognition** | ✅ Complete | Offline faster-whisper (small.en) |
| **Text-to-Speech** | ✅ Complete | Piper TTS (lessac-medium voice) |
| **Wake Word Detection** | ✅ Complete | openWakeWord (hey_rhasspy model) |
| **Voice Activity Detection** | ✅ Complete | Silero VAD (ONNX) |
| **LLM Integration** | ⏳ In Progress | Local Qwen2.5 models via ONNX Runtime |
| **Windows Automation** | ⏳ In Progress | UI Automation, process control, file ops |
| **Long-term Memory** | ⏳ In Progress | ChromaDB + SQLite vector storage |
| **Browser Automation** | ⏳ Planned | Playwright integration |
| **Video Processing** | 📋 Planned | FFmpeg + OpenCV clipping |
| **YouTube Publishing** | 📋 Planned | YouTube Data API integration |

---

## 🏗 Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      Sir-Kit Architecture                        │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │
│  │  Microphone │──▶│    VAD      │──▶│  Wake Word  │              │
│  │  (48kHz)    │   │  (Silero)   │   │  (openWake) │              │
│  └─────────────┘   └─────────────┘   └──────┬──────┘              │
│                                             │                      │
│  ┌─────────────┐  ┌─────────────┐  ┌───────▼──────┐              │
│  │    ASR      │◀──│  Orchestrator│──▶│     LLM       │              │
│  │ (Whisper)   │   │  (State)     │   │  (Qwen2.5)    │              │
│  └─────────────┘   └─────────────┘   └───────┬──────┘              │
│                                             │                      │
│  ┌─────────────┐  ┌─────────────┐  ┌───────▼──────┐              │
│  │    TTS      │◀──│  Response    │◀──│    Memory     │              │
│  │  (Piper)    │   │  Formatter   │   │  (ChromaDB)   │              │
│  └─────────────┘   └─────────────┘   └─────────────┘              │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🛠 Technology Stack

| Layer | Technology |
|-------|------------|
| **Language** | Python 3.12 |
| **Voice I/O** | sounddevice, soundfile |
| **VAD** | Silero VAD (ONNX Runtime) |
| **Wake Word** | openWakeWord (ONNX) |
| **ASR** | faster-whisper (CTranslate2) |
| **TTS** | Piper TTS (ONNX Runtime) |
| **LLM** | Qwen2.5 via ONNX Runtime (planned) / GGUF via llama.cpp |
| **Memory** | ChromaDB + SQLite |
| **Windows Automation** | UI Automation (COM), pywin32 |
| **Browser** | Playwright |
| **Config** | Pydantic + YAML |
| **Testing** | pytest + hypothesis |

---

## 💻 Hardware Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| **CPU** | 4 cores | 8+ cores (AVX2) |
| **RAM** | 16 GB | 32 GB |
| **GPU** | 4 GB VRAM | 8+ GB VRAM (RTX 3060+) |
| **Storage** | 20 GB | 50+ GB (models + cache) |
| **OS** | Windows 10/11 | Windows 11 |

*Tested on: Intel i5-13420H, 16 GB DDR5, RTX 3050 6 GB, Windows 11*

---

## 🚀 Quick Start

### Prerequisites
- Python 3.12+
- NVIDIA GPU with CUDA 12+ drivers
- Git
- Windows 10/11

### Installation
```bash
# Clone repository
git clone https://github.com/yourusername/Sir-Kit.git
cd Sir-Kit

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate

# Install dependencies
pip install -e .

# Install ML dependencies (when approved)
# pip install transformers==5.26.0 optimum[onnxruntime]==2.3.1 accelerate==1.16.0 onnx==1.23.2

# Configure cache directories (required before downloads)
# PowerShell (Windows):
$env:HF_HOME = "D:\cache\huggingface"
$env:TMPDIR = "E:\tmp"

# Bash (Linux/macOS/Git Bash):
# export HF_HOME="${HF_HOME:-$HOME/.cache/huggingface}"
# export TMPDIR="${TMPDIR:-/tmp}"

# Run
python -m sirkit
```

---

## 📦 Configuration

Configuration is managed via `config/default.yaml` with optional `config/local.yaml` override:

```yaml
# Key settings
audio:
  sample_rate_in: 48000
  block_size: 480

voice:
  wakeword:
    model: "hey_rhasspy_v0.1.onnx"
    sensitivity: 0.5
  asr:
    model: "small.en"
    device: "cuda"
  tts:
    model: "en_US-lessac-medium.onnx"

llm:
  primary:
    model: "qwen2.5-3b-instruct-q4_k_m.gguf"
    n_gpu_layers: 999
```

---

## 🗺 Roadmap

### Phase 0 ✅ — Environment & Architecture
- [x] Environment validation
- [x] Architecture design
- [x] Dependency verification

### Phase 1 ✅ — Voice Foundation
- [x] Audio I/O pipeline
- [x] Silero VAD integration
- [x] openWakeWord (Hey Rhasspy)
- [x] faster-whisper ASR
- [x] Piper TTS
- [x] Conversation orchestrator

### Phase 2 ⏳ — Local AI Brain (Awaiting Approval)
- [ ] ONNX Runtime + Qwen2.5 INT4/FP16
- [ ] SQLite + ChromaDB memory
- [ ] LLM integration with streaming
- [ ] Context-aware responses

### Phase 3 📋 — Windows Automation
- [ ] UI Automation wrapper
- [ ] Application control
- [ ] File system operations
- [ ] System settings

### Phase 4 📋 — Autonomous Skills
- [ ] Multi-step task planning
- [ ] Tool use / function calling
- [ ] Approval workflows

### Phase 5 📋 — Browser Automation
- [ ] Playwright integration
- [ ] Authentication management
- [ ] Web scraping

### Phase 6 📋 — Media Pipeline
- [ ] Video clipping (FFmpeg)
- [ ] Subtitle generation
- [ ] YouTube publishing

---

## 📊 Current Status

| Component | Phase | Status |
|-----------|-------|--------|
| Voice Pipeline | 1 | ✅ Complete (mock LLM) |
| Wake Word | 1 | ✅ Complete |
| ASR | 1 | ✅ Complete |
| TTS | 1 | ✅ Complete |
| LLM (ONNX) | 2 | ⏳ Awaiting approval |
| Memory | 2 | 📋 Planned |
| Windows Automation | 3 | 📋 Planned |
| Browser Automation | 5 | 📋 Planned |
| Video Pipeline | 6 | 📋 Planned |

---

## 🤝 Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development guidelines.

### Commit Convention
We use [Conventional Commits](https://www.conventionalcommits.org/):
```
feat(voice): add wake word confirmation logic
fix(audio): fix microphone buffer underrun
docs: update architecture diagram
test(llm): add streaming response tests
```

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

## 🙏 Acknowledgments

- [openWakeWord](https://github.com/dscripka/openWakeWord)
- [faster-whisper](https://github.com/guillaumekln/faster-whisper)
- [Piper TTS](https://github.com/rhasspy/piper)
- [ONNX Runtime](https://github.com/microsoft/onnxruntime)
- [Transformers](https://github.com/huggingface/transformers)
- [Qwen](https://github.com/QwenLM/Qwen)