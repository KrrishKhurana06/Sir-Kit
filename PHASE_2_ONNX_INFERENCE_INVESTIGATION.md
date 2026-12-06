# SIR-KIT — Phase 2 ONNX Inference Investigation

**Date:** 2026-12-07  
**Status:** Investigation Complete — Awaiting Owner Approval for Implementation  

---

## 1. Executive Summary

This investigation evaluates the feasibility of running Qwen2.5-3B-Instruct locally using ONNX Runtime on Windows 10 with an RTX 3050 6 GB GPU.

**Verdict: FEASIBLE WITH LIMITATIONS**

| Aspect | Assessment |
|--------|------------|
| **ONNX Runtime GPU Support** | ✅ Available (CUDAExecutionProvider in ORT 1.32.0) |
| **GPU Hardware** | ✅ RTX 3050 6 GB (4 GB usable VRAM) |
| **ONNX Model Availability** | ⚠️ **Limited** — No official Qwen2.5-3B ONNX export; community versions have issues |
| **Quantized ONNX Models** | ❌ **Not readily available** — Most community ONNX exports are full precision (12+ GB) |
| **GPU VRAM** | ⚠️ **Tight** — 4 GB usable; full precision models exceed capacity |
| **llama.cpp Alternative** | ❌ **Blocked** — Prebuilt binaries blocked by Windows Application Control |

**Recommendation:** Proceed with ONNX Runtime + **quantized ONNX export of Qwen2.5-3B** (requires model conversion), OR pursue Application Control exception for llama.cpp server as primary path.

---

## 2. Existing Environment Audit

### 2.1 Python Environment
| Component | Version | Status |
|-----------|---------|--------|
| Python | 3.12.10 | ✅ |
| ONNX Runtime | 1.32.0 | ✅ |
| ONNX Runtime GPU | 1.32.0 | ✅ |
| Available Providers | `['TensorrtExecutionProvider', 'CUDAExecutionProvider', 'CPUExecutionProvider']` | ✅ GPU available |
| PyTorch | 2.15.0+cpu | ⚠️ CPU-only (no CUDA) |
| CUDA Driver | 13.5 (Driver 621.24) | ✅ |
| Transformers | Not installed | ❌ (can be added) |
| ONNX | Not installed | ❌ (can be added) |

### 2.2 Hardware Constraints
| Component | Specification | Constraint |
|-----------|---------------|------------|
| GPU | RTX 3050 6 GB Laptop | 4 GB usable VRAM (OS reserves ~2 GB) |
| CPU | i5-13420H (8C/12T, AVX2) | ✅ Good for CPU inference |
| RAM | 16 GB DDR5-5600 | ⚠️ Limited for large models + OS |
| Storage D: | 95.9 GB free | ✅ Ample |
| Storage E: | 17.8 GB free | ✅ Ample for cache |

### 2.3 Existing Model Assets
| Model | Format | Size | Location | Status |
|-------|--------|------|----------|--------|
| Qwen2.5-3B-Instruct | GGUF Q4_K_M | 1.9 GB | `D:\Sir-Kit\models\llm\` | ✅ Downloaded |
| Qwen2.5-3B-Instruct | Safetensors (official) | 5.8 GB | Hugging Face Hub | Available |
| Hey Rhasspy | ONNX | 204 KB | `D:\Sir-Kit\models\wakeword\` | ✅ Working |
| Silero VAD | ONNX | 1.8 MB | Package resources | ✅ Working |

### 2.4 Current LLM Architecture
- **Interface**: Abstract `LLMClient` with `MockLLMClient` and `LlamaCppServerClient`
- **Manager**: `LLMManager` with fallback support
- **Config**: `config/default.yaml` specifies `qwen2.5-3b-instruct-q4_k_m.gguf` as primary
- **Interface**: OpenAI-compatible `/v1/chat/completions` + streaming

---

## 3. ONNX Model Source and License Analysis

### 3.1 Official Qwen2.5-3B-Instruct (Qwen/Qwen2.5-3B-Instruct)
| Property | Value |
|----------|-------|
| **Source** | Hugging Face: `Qwen/Qwen2.5-3B-Instruct` |
| **Format** | Safetensors (2 shards, 5.8 GB total) |
| **License** | Apache-2.0 |
| **ONNX Export** | ❌ **Not officially provided** |
| **Quantization** | Requires conversion |

### 3.2 Community ONNX Exports

| Repository | Format | Size | Status |
|------------|--------|------|--------|
| `Phil-AT/Qwen2.5-3B-Instruct_onnx` | ONNX (FP32) | 12.9 GB | ❌ Full precision — too large |
| `aamocualg-hse/qwen2.5-3b-instruct-onnx` | ONNX (FP32) | ~13 GB | ❌ Full precision — too large |
| `onnx-community/Qwen2.5-3B-Instruct` | ONNX (multiple) | Unknown | ❌ Requires auth (401) |
| `onnx-community/Qwen2.5-Coder-3B-Instruct` | ONNX (FP16/INT8/INT4) | Multiple | ✅ Quantized variants exist |

### 3.3 License Compliance
| Model | License | Commercial Use | Notes |
|-------|---------|----------------|-------|
| Official Qwen2.5-3B | Apache-2.0 | ✅ | Attribution required |
| Community ONNX exports | Apache-2.0 (derived) | ✅ | Verify each repo |
| GGUF Q4_K_M (bartowski) | Apache-2.0 | ✅ | Quantized from Apache-2.0 |

---

## 4. Compatibility Analysis

### 4.1 ONNX Runtime on Windows + RTX 3050
| Factor | Status | Notes |
|--------|--------|-------|
| **CUDAExecutionProvider** | ✅ Available | ORT 1.32.0 includes CUDA 12/13 support |
| **CUDA Version Match** | ✅ | Driver 621.24 = CUDA 13.5; ORT 1.32 supports CUDA 12+ |
| **TensorRT Provider** | ✅ Available | Optional optimization |
| **CPU Fallback** | ✅ | `CPUExecutionProvider` always available |
| **VRAM Limit** | ⚠️ Critical | 4 GB usable; models must fit or use CPU offload |

### 4.2 Model Format Compatibility
| Format | ONNX Runtime Support | Notes |
|--------|---------------------|-------|
| ONNX (FP32/FP16) | ✅ Native | Standard |
| ONNX (INT8/INT4 quantized) | ✅ Native | Via `quantization` tools |
| GGUF | ❌ | Requires llama.cpp |
| Safetensors | ❌ Direct | Requires conversion to ONNX |
| PyTorch `.bin` | ❌ Direct | Requires conversion |

### 4.3 PyTorch Constraint
- **PyTorch is CPU-only** (2.15.0+cpu) — cannot use CUDA for model conversion
- **Workaround**: Use ONNX Runtime's CUDA EP directly; conversion can use CPU PyTorch

---

## 5. Inference Engine Comparison

### 5.1 Option Comparison Matrix

| Criterion | llama.cpp Server | ONNX Runtime + ONNX Model | ONNX Runtime GenAI | llama-cpp-python |
|-----------|------------------|---------------------------|-------------------|------------------|
| **Windows App Control** | ✅ Prebuilt works | ✅ Pure Python | ✅ Pure Python | ❌ Blocks native DLLs |
| **Build Tools Required** | ❌ No | ❌ No | ❌ No | ✅ Yes (blocked) |
| **GPU Acceleration** | ✅ CUDA | ✅ CUDA EP | ✅ CUDA EP | ✅ CUDA |
| **Process Isolation** | ✅ Separate process | ❌ In-process | ❌ In-process | ❌ In-process |
| **OpenAI API Compatible** | ✅ Native | ⚠️ Custom wrapper | ⚠️ Custom wrapper | ⚠️ Custom wrapper |
| **Model Hot-Swap** | ✅ Restart server | ⚠️ Reload session | ⚠️ Reload session | ⚠️ Restart |
| **Streaming Support** | ✅ Native | ✅ Via generator | ✅ Native | ✅ Native |
| **Model Format** | GGUF | ONNX | ONNX | GGUF |
| **Quantized Models** | ✅ Q4_K_M etc. | ⚠️ Need export | ⚠️ Need export | ✅ Native |
| **Build Tools** | ❌ Not needed | ❌ Not needed | ❌ Not needed | ✅ Required |
| **App Control Blocker** | ✅ Works | ✅ Works | ✅ Works | ❌ Blocks |

### 5.2 Technical Feasibility

| Engine | Verdict | Rationale |
|--------|---------|-----------|
| **llama.cpp Server** | ❌ **BLOCKED** | Windows Application Control blocks all `.exe` |
| **ONNX Runtime + ONNX Model** | ✅ **FEASIBLE** | Pure Python, CUDA EP works, App Control OK |
| **ONNX Runtime GenAI** | ⚠️ LIMITED | Windows support immature; limited model coverage |
| **llama-cpp-python** | ❌ BLOCKED | Requires Build Tools + native DLL compilation |

---

## 6. Recommended Architecture

### 6.1 Primary Recommendation: ONNX Runtime + Quantized ONNX Export

```
┌─────────────────────────────────────────────────────────────────┐
│                    Sir-Kit Voice Pipeline                        │
├─────────────────────────────────────────────────────────────────┤
│  Microphone → VAD → Hey Rhasspy → ASR → Orchestrator            │
│                                        │                         │
│                                        ▼                         │
│                          ┌───────────────────────┐              │
│                          │   LLMManager           │              │
│                          │  (Abstract Interface)  │              │
│                          └───────────┬───────────┘              │
│                                     │                            │
│                    ┌────────────────┼────────────────┐          │
│                    ▼                ▼                ▼          │
│          ┌─────────────────┐ ┌─────────────┐ ┌─────────────┐  │
│          │ ONNX Runtime    │ │ llama.cpp   │ │ MockLLM     │  │
│          │ (Primary)       │ │ Server      │ │ (Fallback)  │  │
│          │ CUDA EP         │ │ (Future)    │ │ (Testing)   │  │
│          └─────────────────┘ └─────────────┘ └─────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

### 6.2 Required Model Pipeline
```
Qwen2.5-3B-Instruct (Safetensors, 5.8 GB)
        │
        ▼
┌──────────────────────────────────────┐
│  Optimum / Optimum-ONNX Export       │
│  (Python, CPU-only PyTorch OK)       │
│  Quantization: INT4 / INT8 / FP16    │
└──────────────────────────────────────┘
        │
        ▼
┌──────────────────────────────────────┐
│  Qwen2.5-3B-Instruct-ONNX (INT4)     │
│  ~1.5-2.0 GB (fits in 4 GB VRAM)     │
└──────────────────────────────────────┘
        │
        ▼
┌──────────────────────────────────────┐
│  ONNX Runtime InferenceSession       │
│  CUDAExecutionProvider               │
│  OpenAI-compatible API Wrapper       │
└──────────────────────────────────────┘
```

### 6.3 LLM Interface Extension
```python
# New class in src/sirkit/ai/llm.py
class ONNXRuntimeClient(LLMClient):
    def __init__(self, model_path: str, providers=None):
        self.session = ort.InferenceSession(model_path, providers=providers)
        # Tokenizer via transformers/tokenizers
    
    async def chat(self, messages, stream=False, **kwargs):
        # Tokenize → ONNX inference → Decode
        # Support streaming via async generator
```

---

## 7. Hardware Feasibility Assessment

### 7.1 VRAM Budget (4 GB Usable)
| Component | VRAM Estimate |
|-----------|---------------|
| OS / Desktop | ~1.5 GB |
| ONNX Runtime (CUDA EP) | ~0.5 GB |
| Qwen2.5-3B INT4 (ONNX) | ~1.2 GB |
| **Total** | **~3.2 GB** |
| **Headroom** | **~0.8 GB** |

✅ **Feasible** with INT4 quantization.

### 7.2 RAM Budget (16 GB)
| Component | RAM Estimate |
|-----------|--------------|
| OS + Apps | ~4 GB |
| Python + ORT + Tokenizer | ~2 GB |
| Model weights (INT4, mmap) | ~1.5 GB |
| **Total** | **~7.5 GB** |
| **Headroom** | **~8.5 GB** |

✅ **Feasible** with comfortable margin.

### 7.3 Expected Performance (Estimates)
| Metric | Estimate | Notes |
|--------|----------|-------|
| **Cold Load** | 2-3 s | Model load + session creation |
| **First Token Latency** | 200-400 ms | Includes tokenization |
| **Generation Throughput** | 30-50 tok/s | RTX 3050, INT4, batch=1 |
| **VRAM Peak** | ~3.5 GB | With OS overhead |

---

## 8. Disk Space Assessment

| Drive | Free Space | Allocation |
|-------|------------|------------|
| **C:** | 19.8 GB | OS, Python, packages |
| **D:** | 95.9 GB | Models (LLM ~2 GB, ASR 463 MB, TTS 60 MB, Wake 2 MB) |
| **E:** | 17.8 GB | Cache (Playwright, ffmpeg temp) |

| Model Asset | Size | Location |
|-------------|------|----------|
| Qwen2.5-3B GGUF Q4_K_M | 1.9 GB | D:\Sir-Kit\models\llm\ |
| Qwen2.5-3B Safetensors (source) | 5.8 GB | Temporary (cache) |
| Qwen2.5-3B ONNX INT4 (exported) | ~1.8 GB | D:\Sir-Kit\models\llm\ |
| ONNX Runtime deps | Included | C:\Users\khura\.venv\ |

**Total D: usage after export:** ~4 GB (well within 95.9 GB free)

---

## 9. Risks and Limitations

| Risk | Severity | Mitigation |
|------|----------|------------|
| **No official Qwen2.5 ONNX export** | High | Use Optimum/ONNX export pipeline; community INT4 exports may exist |
| **Quantization quality loss** | Medium | Test INT4 vs FP16; fallback to FP16 if quality unacceptable |
| **ONNX Runtime GenAI immaturity** | Low | Use core ONNX Runtime + custom wrapper instead |
| **Tokenizer compatibility** | Low | Use `transformers` tokenizer (CPU) with ONNX model |
| **GPU memory fragmentation** | Medium | Use `ort.SessionOptions()` with `gpu_mem_limit` |
| **ONNX export failures** | Medium | Test export pipeline before committing; have GGUF fallback |
| **Tokenization speed** | Low | Tokenizer runs on CPU; negligible vs inference |

---

## 10. Proposed Implementation Steps

### Step 1: Environment Preparation (Day 1)
```bash
# Install required packages
pip install optimum[onnxruntime] transformers tokenizers accelerate

# Verify ONNX Runtime CUDA EP
python -c "import onnxruntime as ort; print(ort.get_available_providers())"
```

### Step 2: Model Export (Day 1-2)
```python
# export_qwen_onnx.py
from optimum.onnxruntime import ORTModelForCausalLM
from transformers import AutoTokenizer

model_id = "Qwen/Qwen2.5-3B-Instruct"
tokenizer = AutoTokenizer.from_pretrained(model_id)
tokenizer.save_pretrained("D:/Sir-Kit/models/llm/qwen2.5-3b-onnx-tokenizer")

# Export with quantization
model = ORTModelForCausalLM.from_pretrained(
    model_id,
    export=True,
    provider="CPUExecutionProvider",  # Export on CPU
    quantization_config={
        "weights_dtype": "int4",  # or "int8", "fp16"
        "algorithm": "awq"  # or "gptq", "rtn"
    }
)
model.save_pretrained("D:/Sir-Kit/models/llm/qwen2.5-3b-onnx-int4")
```

### Step 3: Integration (Day 2-3)
1. Add `ONNXRuntimeClient` to `src/sirkit/ai/llm.py`
2. Update `LLMManager` to support ONNX client
3. Add tokenizer loading in config
4. Update `config/default.yaml` with ONNX model path

### Step 4: Testing & Validation (Day 3)
- Unit tests for ONNX client
- Integration test with voice pipeline
- Latency benchmarking
- Memory profiling

### Step 5: Documentation (Day 3)
- Update `LOCAL_LLM_SETUP.md`
- Record benchmark results
- Document fallback procedures

---

## 11. Exact Dependencies Required

```toml
# pyproject.toml additions
[project.optional-dependencies]
ml = [
    "onnxruntime-gpu==1.32.0",      # CUDA EP
    "optimum[onnxruntime]==1.19.0", # Model export
    "transformers==4.40.0",         # Tokenizer, model loading
    "accelerate==0.30.0",           # Model loading helpers
    "tokenizers==0.19.1",           # Fast tokenizer
    "optimum[onnxruntime-gpu]==1.19.0", # GPU export support
]

# Existing (already installed)
onnxruntime-gpu = "1.32.0"
tokenizers = "0.20.3"
```

**Note**: `transformers`, `optimum`, `accelerate` are NOT currently installed. Installation requires approval.

---

## 12. Explicit Approval Requirements

| Action | Requires Approval | Reason |
|--------|-------------------|--------|
| Install `transformers`, `optimum`, `accelerate` | ✅ Yes | New dependencies, disk space |
| Download Qwen2.5-3B Safetensors (5.8 GB) | ✅ Yes | Large download, cache space |
| Export model to ONNX INT4 | ✅ Yes | Compute time, disk space |
| Test ONNX Runtime inference | ✅ Yes | Validation step |
| Switch LLMManager to ONNX client | ✅ Yes | Architecture change |

---

## 13. Final Recommendation

### Recommended Path: **ONNX Runtime + Quantized ONNX Export**

| Decision | Detail |
|----------|--------|
| **Inference Engine** | ONNX Runtime 1.32.0 with CUDAExecutionProvider |
| **Model** | Qwen2.5-3B-Instruct exported to ONNX INT4 (or INT8/FP16) |
| **GPU Acceleration** | ✅ Feasible (CUDA EP available, 4 GB VRAM sufficient for INT4) |
| **CPU Fallback** | ✅ Feasible (CPUExecutionProvider always available) |
| **Primary Risk** | No official ONNX export; requires Optimum export pipeline |

### Expected Resource Requirements
| Resource | Estimate |
|----------|----------|
| **Model Download** | 5.8 GB (Safetensors source) |
| **ONNX Export Output** | ~1.8 GB (INT4) |
| **VRAM (Inference)** | ~3.5 GB peak |
| **RAM (Inference)** | ~2.5 GB additional |
| **Disk (Models)** | ~4 GB total on D: |
| **Export Time** | 10-30 min (CPU) |

### Main Technical Risks
1. **Export pipeline failure** — Optimum may not support Qwen2.5 architecture perfectly
2. **Quantization quality** — INT4 may degrade reasoning; test FP16/INT8 as fallback
3. **ONNX Runtime CUDA EP bugs** — Rare but possible; CPU fallback exists

### Verdict: **FEASIBLE WITH LIMITATIONS**

The ONNX Runtime path is technically viable and respects all constraints (no Build Tools, no App Control bypass, offline-only). The main limitation is the lack of an official ONNX export, requiring a one-time model conversion step.

---

## 14. Exact Next Steps (Awaiting Approval)

1. **Approve** installation of `transformers`, `optimum`, `accelerate` packages
2. **Approve** download of Qwen2.5-3B-Instruct Safetensors (5.8 GB from Hugging Face)
3. **Approve** ONNX export to INT4 quantized model (~1.8 GB output)
4. **Approve** integration of `ONNXRuntimeClient` into `LLMManager`

**After approval:** Implementation can begin immediately. Estimated 2-3 days to working ONNX inference.

---

**Report generated:** 2026-12-07  
**Investigator:** Senior AI/ML Engineer (Sir-Kit Project)  
**Next Review:** Upon owner approval of dependencies and model download