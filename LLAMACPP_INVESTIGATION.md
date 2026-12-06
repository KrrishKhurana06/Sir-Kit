# SIR-KIT — llama.cpp Prebuilt Windows Server Investigation

**Date:** 2026-12-04  
**Status:** Complete — Ready for Owner Decision  

---

## 1. Official Source Verification

| Property | Value |
|----------|-------|
| **Repository** | `ggerganov/llama.cpp` (official) |
| **Release Page** | https://github.com/ggerganov/llama.cpp/releases |
| **Latest Release** | b12986 (2026-12-04) |
| **Windows Assets** | ✅ Available in every recent release |
| **License** | MIT (llama.cpp) / Model-specific (GGUF weights) |

---

## 2. Available Windows Binaries (Release b12986)

| Binary | Size | Target | Notes |
|--------|------|--------|-------|
| `llama-b12986-bin-win-cuda-13.5-x64.zip` | **223.9 MB** | **CUDA 13.5, x64** | **✅ RECOMMENDED** — Matches RTX 3050 driver CUDA 13.5 |
| `llama-b12986-bin-win-cuda-12.4-x64.zip` | 358.2 MB | CUDA 12.4, x64 | Older CUDA, larger |
| `llama-b12986-bin-win-cpu-x64.zip` | 24.4 MB | CPU only, x64 | Fallback if CUDA fails |
| `llama-b12986-bin-win-vulkan-x64.zip` | 36.8 MB | Vulkan, x64 | Alternative GPU backend |
| `llama-b12986-bin-win-openvino-2026.5-x64.zip` | 102.6 MB | Intel OpenVINO | For iGPU |

**Recommendation**: `llama-b12986-bin-win-cuda-13.5-x64.zip` (223.9 MB) — exact CUDA version match.

---

## 3. Binary Contents

The zip contains:
```
llama-b12986-bin-win-cuda-13.5-x64/
├── llama-server.exe          # Main REST API server (OpenAI-compatible)
├── llama-cli.exe             # Command-line inference
├── llama-embedding.exe       # Embedding generation
├── llama-quantize.exe        # Model quantization
├── llama-gguf-split.exe      # Split large GGUF files
├── *.dll                     # CUDA runtime, cuBLAS, etc. (bundled)
└── LICENSE
```

**Key executable**: `llama-server.exe` — exposes `http://localhost:8080/v1/chat/completions`

---

## 4. RTX 3050 6 GB Suitability

### VRAM Analysis
| Model | Size (Q4_K_M) | GPU Layers | VRAM Needed | Fits? |
|-------|---------------|------------|-------------|-------|
| Qwen2.5-3B-Instruct | 1.9 GB | 999 (all) | ~2.2 GB | ✅ **Yes** |
| Llama-3.1-8B-Instruct | 4.7 GB | ~30 | ~4.5 GB | ⚠️ Tight (4 GB usable) |
| Phi-3.5-mini | 2.2 GB | 999 | ~2.5 GB | ✅ **Yes** |

### Performance Expectations (RTX 3050 6GB, CUDA 13.5)
| Model | Est. tok/s (gen) | Est. tok/s (prompt) |
|-------|------------------|---------------------|
| Qwen2.5-3B (full GPU) | 40-60 | 200-400 |
| Llama-3.1-8B (30 layers GPU) | 20-30 | 150-250 |

### GPU Offload Configuration
```bash
llama-server.exe -m model.gguf -ngl 999 -c 8192 --port 8080
# -ngl 999 = offload all possible layers to GPU
# For 8B: use -ngl 30 to fit in 4 GB VRAM
```

---

## 5. REST API Compatibility

### Endpoints (OpenAI-compatible)
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/v1/chat/completions` | POST | Chat completion (streaming + non-streaming) |
| `/v1/completions` | POST | Legacy completion |
| `/v1/embeddings` | POST | Embeddings (with `-embedding` flag) |
| `/v1/models` | GET | List loaded models |
| `/health` | GET | Health check |

### Request Format
```json
POST /v1/chat/completions
{
  "model": "qwen2.5-3b-instruct",
  "messages": [{"role": "user", "content": "Hello"}],
  "temperature": 0.7,
  "max_tokens": 512,
  "stream": true
}
```

### Response Format
```json
{
  "id": "chatcmpl-123",
  "object": "chat.completion.chunk",
  "choices": [{"delta": {"content": "Hi"}, "index": 0}]
}
```

**✅ Fully compatible** with OpenAI Python client and our planned interface.

---

## 6. Security & Network

| Aspect | Configuration |
|--------|---------------|
| **Binding** | `--host 127.0.0.1` (localhost only, default) |
| **Port** | `--port 8080` (configurable) |
| **Auth** | `--api-key sk-xxx` (optional, not needed for local) |
| **CORS** | `--cors` (disabled by default) |
| **TLS** | Not supported (local only) |
| **Public exposure** | **Never** — binds to 127.0.0.1 by default |

---

## 7. Storage Requirements

| Component | Size |
|-----------|------|
| **Server binary (CUDA 13.5)** | 223.9 MB |
| **Extracted** | ~500 MB |
| **Qwen2.5-3B Q4_K_M** | 1.9 GB |
| **Llama-3.1-8B Q4_K_M** | 4.7 GB |
| **Total (binary + 3B model)** | **~2.4 GB** |
| **Total (binary + 8B model)** | **~5.2 GB** |

**Location**: `D:\Sir-Kit\models\llm\` (planned)

---

## 8. Installation Procedure (No Build Tools)

```powershell
# 1. Download
Invoke-WebRequest -Uri "https://github.com/ggerganov/llama.cpp/releases/download/b12986/llama-b12986-bin-win-cuda-13.5-x64.zip" -OutFile "llama-server.zip"

# 2. Extract
Expand-Archive -Path "llama-server.zip" -DestinationPath "D:\Sir-Kit\llama.cpp"

# 3. Verify
D:\Sir-Kit\llama.cpp\llama-server.exe --version

# 4. Run with model (after model download approval)
D:\Sir-Kit\llama.cpp\llama-server.exe -m D:\Sir-Kit\models\llm\qwen2.5-3b-instruct-q4_k_m.gguf -ngl 999 -c 8192 --port 8080
```

---

## 9. Advantages Over llama-cpp-python

| Factor | llama.cpp Server | llama-cpp-python |
|--------|------------------|------------------|
| **Build Tools** | ❌ Not needed | ✅ Required |
| **Windows App Control** | ✅ Works (prebuilt) | ❌ Blocks native DLLs |
| **Process Isolation** | ✅ Separate process | ❌ In-process |
| **Multi-client** | ✅ Native | ❌ Manual |
| **Model Swapping** | ✅ Hot reload | ❌ Restart |
| **Language Agnostic** | ✅ REST API | ❌ Python only |
| **GPU Memory Isolation** | ✅ OS manages | ⚠️ Shared |

---

## 10. Known Limitations

| Limitation | Workaround |
|------------|------------|
| **No native Python bindings** | Use `openai` or `httpx` client |
| **Model loading at startup** | Restart server to swap models |
| **Single model at a time** | Run multiple servers on different ports |
| **No built-in auth** | Use firewall/localhost binding |
| **Large binary (~224 MB)** | Acceptable for local use |

---

## 11. Recommendation

**Use the prebuilt `llama-b12986-bin-win-cuda-13.5-x64.zip`** for these reasons:
1. **No compilation needed** — respects "no Build Tools" constraint
2. **CUDA 13.5 match** — exact driver version compatibility
3. **RTX 3050 6GB support** — Qwen2.5-3B fits fully, Llama-3.1-8B with 30 layers
4. **OpenAI-compatible API** — drop-in replacement for our mock LLM interface
3. **Process isolation** — crashes don't affect main pipeline
4. **Model hot-swap** — restart server to change models

**Next Step**: Owner approval to download binary (~224 MB) and first model (Qwen2.5-3B, 1.9 GB).