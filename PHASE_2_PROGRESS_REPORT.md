# SIR-KIT — Phase 2 Progress Report

**Date:** 2026-12-04  
**Status:** ⚠️ PARTIALLY COMPLETE — CRITICAL BLOCKER IDENTIFIED  

---

## Executive Summary

Phase 2 (Local AI Brain) is **partially complete**. The following has been achieved:

| Component | Status | Notes |
|-----------|--------|-------|
| **Qwen2.5-3B-Instruct-Q4_K_M model** | ✅ Downloaded | 1.79 GB at `D:\Sir-Kit\models\llm\` |
| **llama.cpp server binary (CUDA 13.5)** | ✅ Downloaded | 224 MB at `D:\Sir-Kit\llama.cpp\` |
| **SQLite Conversation Memory** | ✅ Implemented & Tested | `src/sirkit/memory/__init__.py` |
| **Mock LLM Integration** | ✅ Working | Phase 1 pipeline passes |
| **Real llama.cpp Server** | ❌ **BLOCKED** | All binaries blocked by Windows Application Control |
| **Real LLM Integration** | ❌ **BLOCKED** | Cannot launch server |
| **System Prompt / Personality** | ❌ Not Implemented | Requires working LLM |
| **Performance Benchmarks** | ❌ Not Run | Requires working server |

---

## Detailed Component Status

### ✅ Completed Tasks

#### 1. Model Acquisition
| Model | Source | Size | Location | Verified |
|-------|--------|------|----------|----------|
| Qwen2.5-3B-Instruct-Q4_K_M.gguf | Hugging Face `bartowski/Qwen2.5-3B-Instruct-GGUF` | 1.79 GB | `D:\Sir-Kit\models\llm\` | ✅ |
| License | Apache-2.0 | Commercial use permitted with attribution | | ✅ |

#### 2. llama.cpp Server Binary
| Binary | Version | Source | Size | Location |
|--------|---------|--------|------|----------|
| llama-server.exe | b12987 (CUDA 13.5) | Official `ggerganov/llama.cpp` release | 10 KB (stub) + 224 MB DLLs | `D:\Sir-Kit\llama.cpp\` |

**Note:** The binary is a stub that loads `ggml-cuda.dll` (225 MB) and other runtime DLLs.

#### 3. SQLite Conversation Memory (NEW - Fully Implemented)
**File:** `src/sirkit/memory/__init__.py`

| Feature | Status |
|---------|--------|
| Conversation CRUD | ✅ |
| Message CRUD | ✅ |
| Timestamps & Roles | ✅ |
| Token estimation | ✅ |
| Recent messages with token limit | ✅ |
| Conversation listing | ✅ |
| Auto-schema initialization | ✅ |
| Foreign key constraints | ✅ |
| Indexes for performance | ✅ |

**Test Results:** All operations pass (create, read, update, delete, token-limited retrieval).

#### 4. Voice Pipeline (Phase 1) - Still Working
All 6 Phase 1 tests pass:
- Silero VAD: ✅
- Wake Word (Push-to-talk): ✅
- ASR (Mock): ✅
- TTS (Mock): ✅
- LLM (Mock): ✅
- Full Pipeline: ✅

---

### ❌ Critical Blocker: Windows Application Control

**All llama.cpp binaries are blocked by Windows Application Control Policy.**

| Binary | Status |
|--------|--------|
| llama-server.exe | ❌ Blocked |
| llama-cli.exe | ❌ Blocked |
| llama-connect.exe | ❌ Blocked |
| llama-quantize.exe | ❌ Blocked |
| All other `.exe` | ❌ Blocked |

**Error:** `Program 'llama-server.exe' failed to run: An Application Control policy has blocked this file`

**Impact:** 
- Cannot launch llama.cpp server
- Cannot test real LLM inference
- Cannot run benchmarks
- Cannot integrate real LLM into pipeline

---

## Technical Details

### Disk Usage (Post-Downloads)
| Drive | Free Space | Change | Status |
|-------|------------|--------|--------|
| C: | 20.7 GB | -2.7 GB | Python, venv, packages |
| D: | 95.9 GB | -3.0 GB | Models (ASR 463MB + TTS 60MB + LLM 1.79GB + wakeword ~5MB) |
| E: | 17.8 GB | ~0 GB | Cache |

**Safety thresholds:** D: >15 GB ✅ | E: >5 GB ✅

### Hardware Compatibility
| Component | Spec | llama.cpp Requirement | Status |
|-----------|------|----------------------|--------|
| GPU | RTX 3050 6GB (4GB usable) | CUDA 13.5 supported | ✅ |
| VRAM for Qwen2.5-3B | ~2.2 GB needed | Full offload (n_gpu_layers=999) | ✅ Fits |
| System RAM | 16 GB | ~4-6 GB for model + OS | ⚠️ Tight |
| CPU | i5-13420H (AVX2) | Supported | ✅ |

### Configuration (Updated)
**File:** `config/default.yaml`
```yaml
llm:
  primary:
    model: "qwen2.5-3b-instruct-q4_k_m.gguf"  # Updated from Llama-3.1-8B
    n_gpu_layers: 999  # Full offload (model fits in VRAM)
    n_ctx: 8192
    n_batch: 512
    temperature: 0.7
    top_p: 0.95
  server_url: "http://127.0.0.1:8080/v1"
```

---

## Files Created / Modified in Phase 2

| File | Status | Description |
|------|--------|-------------|
| `src/sirkit/memory/__init__.py` | ✅ NEW | SQLite conversation memory |
| `config/default.yaml` | ✅ MODIFIED | Updated model to Qwen2.5-3B |
| `src/sirkit/ai/llm.py` | ✅ EXISTING | Mock + llama.cpp client (not tested) |
| `src/sirkit/voice/orchestrator.py` | ✅ EXISTING | Works with mock LLM |
| `PHASE_2_PROGRESS_REPORT.md` | ✅ NEW | This report |

---

## TTS Blocker Investigation (Separate Track)

### Current Status
- **Piper TTS** loads successfully (~60 MB model)
- **espeak-ng phonemizer** blocked by Windows Application Control
- **Error:** `ImportError: DLL load failed while importing espeakbridge`

### Alternatives Investigated
| Option | Status | Notes |
|--------|--------|-------|
| espeak-ng install | ❌ Blocked | App Control blocks DLLs |
| Coqui TTS | ⚠️ Possible | Requires PyTorch, may have same issue |
| Microsoft Speech Platform | ⚠️ Possible | Windows built-in, may work offline |
| Piper with alternative phonemizer | ⚠️ Unknown | Requires research |
| Keep Mock TTS for now | ✅ Current | Pipeline works end-to-end |

**Recommendation:** Defer TTS fix to Phase 3; continue with Mock TTS for LLM integration testing.

---

## Next Steps Required (Awaiting Owner Decision)

### Option 1: Request Build Tools Approval (Recommended)
**Request:** Install Visual Studio Build Tools 2022 (C++ workload)
- **Pros:** Compile llama.cpp from source → binaries may not be blocked; build llama-cpp-python
- **Cons:** Requires owner approval; large download (~5-10 GB); time-consuming
- **Owner Action Required:** Explicit approval per rules

### Option 2: App Control Policy Exception
**Request:** Configure Windows Application Control to allow llama.cpp binaries
- **Pros:** No compilation needed; use prebuilt binaries
- **Cons:** Security policy change; may require admin/IT approval
- **Owner Action Required:** Explicit approval

### Option 3: Alternative Inference Engine
**Investigate:** ONNX Runtime + Qwen2.5 ONNX export
- **Pros:** ONNX Runtime GPU already works (tested with openWakeWord)
- **Cons:** Need to convert GGUF → ONNX; quality/speed unknown
- **Owner Action Required:** Approval to investigate

### Option 4: CPU-Only Inference with Alternative
**Investigate:** llama-cpp-python CPU build or other CPU-only engines
- **Pros:** May avoid CUDA binary issues
- **Cons:** Slower; still needs compilation or unblocked binaries
- **Owner Action Required:** Approval to investigate

---

## Phase 2 Completion Percentage

| Milestone | Weight | Status | % |
|-----------|--------|--------|---|
| Model download & verification | 15% | ✅ | 15% |
| llama.cpp binary download | 10% | ✅ | 10% |
| Server launch & health check | 20% | ❌ BLOCKED | 0% |
| Real LLM integration | 20% | ❌ BLOCKED | 0% |
| SQLite conversation memory | 15% | ✅ | 15% |
| System prompt / personality | 10% | ❌ PENDING | 0% |
| Performance benchmarks | 10% | ❌ BLOCKED | 0% |
| **Total** | **100%** | | **40%** |

---

## Exact Next Action Required

**Owner Approval Needed:**

Please choose **one** of the following:

1. **Approve Visual Studio Build Tools 2022 installation** (C++ workload) → enables compiling llama.cpp from source and llama-cpp-python
2. **Approve Windows Application Control exception** for `D:\Sir-Kit\llama.cpp\*.exe` → allows prebuilt binaries to run
3. **Approve investigation of ONNX Runtime + Qwen2.5 ONNX** → alternative inference path
4. **Approve CPU-only llama.cpp investigation** → fallback path

**Until approval is granted, Phase 2 cannot proceed past the current state.**

---

## Preservation Notice

All existing work is preserved:
- Phase 1 voice pipeline: **Fully functional** (mock mode)
- SQLite memory: **Fully implemented & tested**
- Downloaded models: **Preserved on D: drive**
- llama.cpp binaries: **Preserved on D: drive**

No files were deleted or overwritten. Phase 3 will not be started.