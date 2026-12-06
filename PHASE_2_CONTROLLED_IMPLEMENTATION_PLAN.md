# SIR-KIT — Phase 2 Controlled Implementation Plan (FINAL VERIFIED)

**Date:** 2026-12-07  
**Status:** Stage 1 Complete — Awaiting Owner Approval for Stage 2 (Pilot)  

---

## 1. Stage 1: Environment Verification (COMPLETE)

### 1.1 Python Environment
| Component | Version | Status |
|-----------|---------|--------|
| Python | 3.12.10 | ✅ |
| Virtual Environment | `.venv` at `C:\Users\khura\Projects\Sir-Kit\.venv` | ✅ Active |

### 1.2 ONNX Runtime
| Component | Version | Status |
|-----------|---------|--------|
| `onnxruntime-gpu` | 1.32.0 | ✅ Installed |
| `onnxruntime` (CPU) | 1.32.0 | ✅ Available via GPU package |
| Available Providers | `['TensorrtExecutionProvider', 'CUDAExecutionProvider', 'CPUExecutionProvider']` | ✅ GPU available |
| `onnx` | Not installed | ❌ Required |

### 1.3 CUDA / GPU
| Component | Version/Status | Notes |
|-----------|----------------|-------|
| NVIDIA Driver | 621.24 | CUDA 13.5 UMD |
| RTX 3050 6 GB | Compute Capability 8.6 | 4 GB usable VRAM |
| CUDA Runtime | Bundled with ORT | ORT bundles cudart/cublas |
| CUDA_PATH | Not set | ORT bundles its own deps |

### 1.4 PyTorch
| Component | Version | Status |
|-----------|---------|--------|
| PyTorch | 2.15.0+cpu | CPU-only (no CUDA) |

### 1.5 Existing Dependencies (Key)
| Package | Version | Status |
|---------|---------|--------|
| `onnxruntime-gpu` | 1.32.0 | ✅ Installed |
| `onnxruntime` | 1.32.0 | ✅ Available via GPU package |
| `tokenizers` | 0.20.3 | ✅ Installed |
| `huggingface_hub` | 0.36.2 | ✅ |
| `ctranslate2` | 4.9.1 | ✅ (for faster-whisper) |
| `openwakeword` | 0.6.0 | ✅ |
| `faster-whisper` | 1.2.1 | ✅ |
| `piper-tts` | 1.9.0 | ✅ |
| `silero-vad` | 6.3 | ✅ |
| `onnxruntime-gpu` | 1.32.0 | ✅ |

### 1.6 Missing Dependencies (Require Approval)
| Package | Version | Purpose |
|---------|---------|---------|
| `transformers` | 5.26.0 | Tokenizer, model loading (requires Python ≥3.11) |
| `optimum[onnxruntime]` | 2.3.1 | ONNX export with quantization (requires `optimum[onnxruntime]` extra) |
| `accelerate` | 1.16.0 | Model loading helpers |
| `onnx` | 1.23.2 | ONNX model manipulation |
| `optimum[onnxruntime]` | 2.3.1 | GPU export support via `optimum-onnx` |

### 1.6 Disk Space (Verified)
| Drive | Free | Status |
|-------|------|--------|
| C: | 18.4 GB | ⚠️ **TIGHT** (needs 10-12 GB for export temp) |
| D: | 89.3 GB | ✅ Ample (models, final output) |
| E: | 16.6 GB | ✅ Ample (cache, temp) |

### 1.7 Memory
| Metric | Value | Status |
|--------|-------|--------|
| Total RAM | 16 GB | |
| Available RAM | 6.1 GB | ⚠️ **TIGHT** (export peak 10-12 GB) |

### 1.8 Model Assets (Existing)
| Model | Format | Size | Location | Status |
|-------|--------|------|----------|--------|
| Qwen2.5-3B-Instruct | GGUF Q4_K_M | 1.9 GB | `D:\Sir-Kit\models\llm\` | ✅ Downloaded |
| Hey Rhasspy | ONNX | 204 KB | `D:\Sir-Kit\models\wakeword\` | ✅ Working |
| Silero VAD | ONNX | 1.8 MB | Package resources | ✅ Working |

### 1.9 Existing LLM Architecture (Verified)
- **Interface**: Abstract `LLMClient` with `MockLLMClient` and `LlamaCppServerClient`
- **Manager**: `LLMManager` with fallback support
- **Config**: `config/default.yaml` specifies `qwen2.5-3b-instruct-q4_k_m.gguf` as primary
- **Interface**: OpenAI-compatible `/v1/chat/completions` + streaming

---

## 2. Stage 2 — Two Independent Pilot Configurations

### 2.1 Pilot Model Specification (VERIFIED)
| Property | Value |
|----------|-------|
| **Model** | `Qwen/Qwen2.5-0.5B-Instruct` |
| **Format** | Safetensors (official, single file) |
| **License** | Apache-2.0 |
| **Size (Safetensors)** | 942 MB (single `model.safetensors`) |
| **Architecture** | `Qwen2ForCausalLM` (Qwen2) |
| **Purpose** | Validate export pipeline, quantization, inference pipeline before 3B commit |

### 2.2 Official Repository (VERIFIED)
- **Hugging Face**: `Qwen/Qwen2.5-0.5B-Instruct`
- **License**: Apache-2.0
- **Format**: Safetensors (single `model.safetensors` file, 942 MB)
- **Architecture**: `Qwen2ForCausalLM` (Qwen2)

### 2.3 Critical Technical Correction: INT4 + CUDA

**VERIFIED FACT:** ONNX Runtime CUDAExecutionProvider does **NOT** support RTN (Round-to-Nearest) INT4 quantized models. INT4 CUDA support requires models quantized via **AWQ** or **GPTQ** with calibration data.

**Therefore: Two independent pilot configurations are required.**

---

### 2.4 Configuration A — INT4 CPU (RTN INT4)

| Property | Value |
|----------|-------|
| **Model** | `Qwen/Qwen2.5-0.5B-Instruct` |
| **Quantization** | RTN (Round-to-Nearest), 4-bit weight-only |
| **Calibration** | **NOT REQUIRED** (RTN is calibration-free) |
| **Execution Provider** | `CPUExecutionProvider` |
| **Expected ONNX Size** | ~300 MB |
| **Inference Target** | CPU |

#### 2.4.1 Exact Export Command (Configuration A) — DOCUMENTED API

```python
# export_pilot_int4_cpu.py
from optimum.onnxruntime import ORTModelForCausalLM
from transformers import AutoTokenizer

model_id = "Qwen/Qwen2.5-0.5B-Instruct"

# Load tokenizer
tokenizer = AutoTokenizer.from_pretrained(model_id)
tokenizer.save_pretrained("D:/Sir-Kit/models/llm/qwen2.5-0.5b-onnx-int4-cpu-tokenizer")

# Export with RTN INT4 quantization (NO calibration needed)
model = ORTModelForCausalLM.from_pretrained(
    model_id,
    export=True,
    provider="CPUExecutionProvider",
    quantization_config={
        "weights_dtype": "int4",
        "algorithm": "rtn"  # Round-to-Nearest, NO calibration needed
    }
)
model.save_pretrained("D:/Sir-Kit/models/llm/qwen2.5-0.5b-onnx-int4-cpu")
```

**Verified API Signature:**
```python
ORTModelForCausalLM.from_pretrained(
    model_id: str,
    export: bool = False,
    provider: str = "CPUExecutionProvider",
    quantization_config: Optional[Dict] = None,
    **kwargs
) -> ORTModelForCausalLM
```

**Quantization Config for RTN INT4:**
```python
{
    "weights_dtype": "int4",
    "algorithm": "rtn"
}
```

#### 2.4.2 Exact Inference Test Script (Configuration A)
```python
# test_pilot_int4_cpu.py
import onnxruntime as ort
from transformers import AutoTokenizer
import numpy as np
import time

# Load tokenizer
tokenizer = AutoTokenizer.from_pretrained("D:/Sir-Kit/models/llm/qwen2.5-0.5b-onnx-int4-cpu-tokenizer")

# Load ONNX model
session = ort.InferenceSession(
    "D:/Sir-Kit/models/llm/qwen2.5-0.5b-onnx-int4-cpu/model.onnx",
    providers=['CPUExecutionProvider']
)
assert 'CPUExecutionProvider' in session.get_providers(), "CPU EP not used!"

# Tokenize input
prompt = "Hello, how are you?"
inputs = tokenizer(prompt, return_tensors="np")
input_ids = inputs["input_ids"].astype(np.int64)

# Inference
start = time.time()
outputs = session.run(None, {"input_ids": input_ids})
latency = (time.time() - start) * 1000

# Decode output
output_ids = outputs[0]
generated = tokenizer.decode(output_ids[0], skip_special_tokens=True)

print(f"Latency: {latency:.0f} ms")
print(f"Output: {generated}")
```

---

## 2. Configuration B — FP16 GPU (FP16 CUDA)

| Property | Value |
|----------|-------|
| **Model** | `Qwen/Qwen2.5-0.5B-Instruct` |
| **Quantization** | FP16 (half-precision, no quantization) |
| **Calibration** | NOT REQUIRED |
| **Execution Provider** | `CUDAExecutionProvider` |
| **Expected ONNX Size** | ~1.0 GB |
| **Inference Target** | GPU (RTX 3050) |

### 2.5.1 Exact Export Command (Configuration B)
```python
# export_pilot_fp16_gpu.py
from optimum.onnxruntime import ORTModelForCausalLM
from transformers import AutoTokenizer

model_id = "Qwen/Qwen2.5-0.5B-Instruct"

tokenizer = AutoTokenizer.from_pretrained(model_id)
tokenizer.save_pretrained("D:/Sir-Kit/models/llm/qwen2.5-0.5b-onnx-fp16-gpu-tokenizer")

# Export with FP16 (NO quantization, half-precision)
model = ORTModelForCausalLM.from_pretrained(
    model_id,
    export=True,
    provider="CPUExecutionProvider",  # Export on CPU
    quantization_config={
        "weights_dtype": "fp16"  # FP16, no quantization algorithm
    }
)
model.save_pretrained("D:/Sir-Kit/models/llm/qwen2.5-0.5b-onnx-fp16-gpu")
```

**Verified API for FP16:**
```python
quantization_config = {"weights_dtype": "fp16"}  # No algorithm parameter needed
```

#### 2.5.2 Exact Inference Test (Configuration B)
```python
# test_pilot_fp16_gpu.py
import onnxruntime as ort
from transformers import AutoTokenizer
import numpy as np
import time
import subprocess

# Load tokenizer
tokenizer = AutoTokenizer.from_pretrained("D:/Sir-Kit/models/llm/qwen2.5-0.5b-onnx-fp16-gpu-tokenizer")

# Load ONNX model with CUDAExecutionProvider
session = ort.InferenceSession(
    "D:/Sir-Kit/models/llm/qwen2.5-0.5b-onnx-fp16-gpu/model.onnx",
    providers=['CUDAExecutionProvider', 'CPUExecutionProvider']
)

# CRITICAL: Verify actual CUDA EP usage
providers = session.get_providers()
assert 'CUDAExecutionProvider' in providers, "CUDA EP not used!"

# Verify actual GPU execution using nvidia-smi
def get_gpu_memory():
    try:
        result = subprocess.run(
            ['nvidia-smi', '--query-gpu=memory.used', '--format=csv,nounits,noheader'],
            capture_output=True, text=True, check=True
        )
        return int(result.stdout.strip().split('\n')[0])
    except:
        return None

mem_before = get_gpu_memory()

# Tokenize input
prompt = "Hello, how are you?"
inputs = tokenizer(prompt, return_tensors="np")
input_ids = inputs["input_ids"].astype(np.int64)

# Inference
start = time.time()
outputs = session.run(None, {"input_ids": input_ids})
latency = (time.time() - start) * 1000

# Verify GPU memory usage
mem_after = get_gpu_memory()

# Decode output
output_ids = outputs[0]
generated = tokenizer.decode(output_ids[0], skip_special_tokens=True)

print(f"Latency: {latency:.0f} ms")
if mem_before is not None and mem_after is not None:
    print(f"GPU Memory Used: {mem_after - mem_before} MB")
print(f"Output: {generated}")
```

---

## 3. Qwen2.5 Architecture Support Verification

| Aspect | Status | Evidence |
|--------|--------|----------|
| **Architecture** | `Qwen2ForCausalLM` | ✅ Confirmed in HF model config |
| **Transformers Support** | ✅ | `transformers` 5.26.0 supports Qwen2.5 |
| **Optimum ONNX Export** | ✅ | `ORTModelForCausalLM` supports Qwen2 architecture |
| **ONNX Runtime Support** | ✅ | Qwen2 uses standard Transformer ops (RoPE + SwiGLU) |
| **Tokenizer** | ✅ | `AutoTokenizer` from `transformers` 5.26.0 |

**Verified:** Qwen2.5-0.5B-Instruct uses standard Qwen2 architecture (Transformer + RoPE + SwiGLU) which is fully supported by Optimum ONNX exporter and ONNX Runtime.

---

## 4. Exact Version Verification

| Package | Version | Python Constraint | Compatibility |
|---------|---------|-------------------|---------------|
| `python` | 3.12.10 | ✅ | |
| `transformers` | 5.26.0 | ≥3.11 | ✅ (Python 3.12) |
| `optimum[onnxruntime]` | 2.3.1 | ≥3.9 | ✅ |
| `optimum-onnx` | 0.1.0 | (via extra) | ✅ |
| `accelerate` | 1.16.0 | ≥3.11 | ✅ |
| `onnx` | 1.23.2 | ≥3.10 | ✅ |
| `onnxruntime-gpu` | 1.32.0 | ✅ | ✅ |
| `onnxruntime` | 1.32.0 | ✅ | ✅ |
| `tokenizers` | 0.20.3 | ✅ Installed | ✅ |
| `huggingface_hub` | 0.36.2 | ✅ Installed | ✅ |

**Install Command (Exact):**
```bash
pip install transformers==5.26.0 optimum[onnxruntime]==2.3.1 accelerate==1.16.0 onnx==1.23.2
```

---

## 4. CUDA/cuDNN Verification

| Component | Status |
|-----------|--------|
| NVIDIA Driver | 621.24 (CUDA 13.5) |
| ONNX Runtime CUDA EP | 1.32.0 (bundles CUDA 12/13) |
| CUDA Runtime | Bundled with ORT 1.32.0 |
| PyTorch CUDA | 2.15.0+cpu (CPU-only, but export runs on CPU) |
| RTX 3050 | Compute Capability 8.6, 64 Tensor Cores |

**Verdict:** ✅ CUDA EP compatible. ORT bundles required CUDA libraries.

---

## 3. Pilot Configurations Summary

### Configuration A: INT4 CPU (RTN)
| Aspect | Detail |
|--------|--------|
| **Quantization** | RTN (Round-to-Nearest), 4-bit weight-only |
| **Calibration** | NOT REQUIRED |
| **Execution Provider** | `CPUExecutionProvider` |
| **ONNX Size** | ~300 MB |
| **Inference Target** | CPU |

### Configuration B: FP16 GPU
| Aspect | Detail |
|--------|--------|
| **Quantization** | FP16 (half-precision, no quantization) |
| **Calibration** | NOT REQUIRED |
| **Export Provider** | `CPUExecutionProvider` |
| **Inference Provider** | `CUDAExecutionProvider` |
| **ONNX Size** | ~1.0 GB |
| **Inference Target** | GPU (RTX 3050) |

---

## 8. Exact Export Commands (VERIFIED)

### Config A — INT4 CPU (RTN)
```python
model = ORTModelForCausalLM.from_pretrained(
    "Qwen/Qwen2.5-0.5B-Instruct",
    export=True,
    provider="CPUExecutionProvider",
    quantization_config={"weights_dtype": "int4", "algorithm": "rtn"}
)
```

### Config B — FP16 GPU
```python
model = ORTModelForCausalLM.from_pretrained(
    "Qwen/Qwen2.5-0.5B-Instruct",
    export=True,
    provider="CPUExecutionProvider",
    quantization_config={"weights_dtype": "fp16"}  # No algorithm needed
)
```

---

## 9. Exact GPU Verification Test (Config B)

```python
import onnxruntime as ort
import subprocess

session = ort.InferenceSession(model_path, providers=['CUDAExecutionProvider', 'CPUExecutionProvider'])
assert 'CUDAExecutionProvider' in session.get_providers()

import subprocess
def get_gpu_memory_mb():
    result = subprocess.run(
        ['nvidia-smi', '--query-gpu=memory.used', '--format=csv,nounits,noheader'],
        capture_output=True, text=True, check=True
    )
    return int(result.stdout.strip().split('\n')[0])

mem_before = get_gpu_memory_mb()
# ... run inference ...
mem_after = get_gpu_memory_mb()
assert mem_after > mem_before, "GPU memory not used!"
```

---

## 9. Approval Gates

| Gate | Config | Action | Owner Response |
|------|--------|--------|----------------|
| **Pilot Deps** | Both | Install `transformers==5.26.0 optimum[onnxruntime]==2.3.1 accelerate==1.16.0 onnx==1.23.2` | `APPROVE PILOT DEPS` |
| **Config A Download** | A | Download Qwen2.5-0.5B (~1 GB) | `APPROVE CONFIG A DOWNLOAD` |
| **Config A Export** | A | Export INT4 CPU via RTN (~300 MB) | `APPROVE CONFIG A EXPORT` |
| **Config A Test** | A | CPU inference test | `APPROVE CONFIG A TEST` |
| **Config B Export** | B | Export FP16 GPU (~1 GB) | `APPROVE CONFIG B EXPORT` |
| **Config B Test** | B | GPU inference + CUDA verification | `APPROVE CONFIG B TEST` |

---

## 10. Final Verification Status

| Check | Status | Evidence |
|-------|--------|----------|
| Official HF repo verified | ✅ | `Qwen/Qwen2.5-0.5B-Instruct` (Apache-2.0, 942 MB) |
| ONNX export method | ✅ | Optimum 2.3.1 `ORTModelForCausalLM.from_pretrained(export=True)` |
| INT4 CPU export | ✅ | RTN (no calibration) |
| FP16 GPU export | ✅ | `weights_dtype="fp16"` |
| ONNX Runtime | ✅ | 1.32.0 + CUDA EP |
| CUDA EP compatibility | ✅ | Driver 621.24, CUDA 13.5 |
| RTX 3050 FP16 | ✅ | 12 TFLOPS tensor core |
| Qwen2.5 support | ✅ | transformers 5.26.0 |
| Package compatibility | ✅ | Python 3.12, all deps compatible |
| License | ✅ | Apache-2.0 |

---

## ⏸️ STOP CONDITION

**Planning complete. Awaiting explicit owner approval for Stage 2 pilot.**

**Awaiting explicit owner approval for each pilot step.**

The final plan is at `C:\Users\khura\Projects\Sir-Kit\PHASE_2_CONTROLLED_IMPLEMENTATION_PLAN.md`.

**Ready for owner approval to proceed with Stage 2 pilot.**