# FreeToken Demo & Hardware Guide (2× NVIDIA L40)

This document provides a guide for running FreeToken on a **2× NVIDIA L40 (48 GB VRAM each / 96 GB total)** server, including top recommended models, memory footprints, and daemon commands.

---

## 1. Environment & Server Setup

FreeToken is installed with CUDA acceleration support and configured via the `.env` file.

### Configuration (`.env`)
```env
PORT=4012
```

### Running the Supervisor Daemon
```bash
# Start the persistent daemon supervisor (reads PORT from .env by default)
ft daemon

# Check daemon health
ft daemon self

# Check engine and model status
ft daemon status
```

---

## 2. Top 3 Recommended Models for 2× NVIDIA L40

The NVIDIA L40 features Ada Lovelace architecture (`sm_89`), offering native hardware support for **FP8, BF16, and NVFP4 (Marlin/Triton)**.

### 🥇 1. `Qwen/Qwen3.6-35B-A3B-FP8` *(The Overall Best Pick)*
* **Architecture**: MoE (35B total, ~3.5B active per token, 8 routed experts)
* **VRAM Footprint**: ~35 GB (FP8) or ~18 GB (`nvidia/Qwen3.6-35B-A3B-NVFP4`)
* **Why it's #1**:
  * **100% Resident in VRAM**: Fits entirely inside the 96 GB VRAM with ~60 GB left for large context windows (128k+ tokens) and high concurrency.
  * **Blazing Speed**: Delivers 70B-grade intelligence at the inference latency of a 3B model.
  * **Ada Lovelace Optimized**: Uses native FP8 Tensor Cores.
* **Launch via Daemon**:
  ```bash
  ft daemon start Qwen/Qwen3.6-35B-A3B-FP8 --port 4012 -- --tp-size 2
  ```

---

### 🥈 2. `deepseek-ai/DeepSeek-V4-Flash-0731` *(Best for Deep Reasoning & Coding)*
* **Architecture**: Frontier MoE with Multi-Head Latent Attention (MLA)
* **VRAM Footprint**: ~40–60 GB with FreeToken elastic MoE cache
* **Why it's #2**:
  * **Top-Tier Agent & Coding Performance**: SOTA reasoning, math, and code generation.
  * **FreeToken LRU Cache Optimized**: Your 96 GB VRAM allows caching virtually all active experts in GPU memory while streaming background/rarely used experts smoothly.
* **Launch via Daemon**:
  ```bash
  ft daemon start deepseek-ai/DeepSeek-V4-Flash-0731 --port 4012 -- --moe-cache-auto
  ```

---

### 🥉 3. `google/gemma-4-26B-A4B-it` / `nvidia/Gemma-4-26B-A4B-NVFP4` *(Best for Low Latency & Agents)*
* **Architecture**: MoE (26B total, 4B active) with hybrid Sliding Window + Global Attention
* **VRAM Footprint**: ~14 GB (NVFP4) to ~26 GB (Q4_0 GGUF) / ~52 GB (BF16)
* **Why it's #3**:
  * **Ultra-Fast Interactive Response**: Minimal latency for live chat and agent tool-calling loops.
  * **High Concurrency**: The compact NVFP4 footprint leaves ~80 GB of VRAM free for massive KV cache and multi-user parallel request batching.
* **Launch via Daemon**:
  ```bash
  ft daemon start nvidia/Gemma-4-26B-A4B-NVFP4 --port 4012 -- --tp-size 2
  ```

---

### Comparison Matrix

| Model | Total / Active Params | VRAM on 2× L40 | Best Use Case |
|---|---|---|---|
| **Qwen3.6-35B-A3B-FP8** | 35B / 3.5B | ~35 GB (Leaves ~60 GB for KV) | **All-round general performance, coding & chat** |
| **DeepSeek-V4-Flash** | Frontier MoE | ~45–65 GB | **Complex reasoning, math & heavy software tasks** |
| **Gemma-4-26B-A4B-NVFP4** | 26B / 4B | ~14 GB (Leaves ~80 GB for KV) | **Low latency, tool calling, high concurrent users** |

---

## 3. Full Supported Model Catalog

### MoE Models (Edge-Native Offload / Hybrid / Fused)

| Model Family | Checkpoint / Repo ID | Quantization Formats |
|---|---|---|
| **DeepSeek-V4** | `deepseek-ai/DeepSeek-V4-Flash-0731`<br>`deepseek-ai/DeepSeek-V4-Flash` | `ds_fp4`, `BF16` |
| **GLM-5.2 / GLM-4.7** | `zai-org/GLM-5.2-NVFP4`<br>`zai-org/GLM-4.7`, `nvidia/GLM-4.7-NVFP4` | `NVFP4`, `BF16` |
| **Qwen3.6 / Qwen3.5 MoE** | `Qwen/Qwen3.6-35B-A3B`<br>`Qwen/Qwen3.6-35B-A3B-FP8`<br>`nvidia/Qwen3.6-35B-A3B-NVFP4`<br>`Qwen/Qwen3.5-35B-A3B`, `Qwen/Qwen3.5-35B-A3B-FP8` | `BF16`, `FP8_block`, `NVFP4` |
| **Qwen3 MoE** | `Qwen/Qwen3-30B-A3B`<br>`Qwen/Qwen3-30B-A3B-Thinking-2507` | `BF16` |
| **Gemma-4 MoE** | `google/gemma-4-26B-A4B-it`<br>`nvidia/Gemma-4-26B-A4B-NVFP4` | `BF16`, `GGUF (Q4_0)`, `NVFP4` |
| **gpt-oss** | `openai/gpt-oss-120b`<br>`openai/gpt-oss-20b` | `MXFP4` |
| **MiniMax-M2.5 / M3** | `nvidia/MiniMax-M2.5-NVFP4`<br>`nvidia/MiniMax-M3-NVFP4` | `NVFP4` |

### Dense Models

| Model Family | Checkpoint / Repo ID | Supported Formats |
|---|---|---|
| **Qwen3.6 Dense** | `Qwen/Qwen3.6-27B`<br>`Qwen/Qwen3.6-27B-FP8`<br>`nvidia/Qwen3.6-27B-NVFP4` | `BF16`, `FP8`, `NVFP4` |
| **Gemma-4 Dense** | `google/gemma-4-12B-it`<br>`nvidia/Gemma-4-31B-IT-NVFP4` | `BF16`, `NVFP4` |
| **Muse-Glimmer** | `meta-models/Muse-Glimmer-30B`<br>`RedHatAI/Muse-Glimmer-30B-NVFP4` | `BF16`, `NVFP4` |
| **Llama 3.1 / Qwen3 / Qwen2** | `meta-llama/Llama-3.1-8B-Instruct`<br>`Qwen/Qwen3-8B`<br>`Qwen/Qwen2-7B` | `BF16`, `FP16` |
| **Mistral** | `mistralai/Mistral-7B-Instruct-v0.3`<br>`mistralai/Mistral-Small-3.1-24B-Instruct-2503` | `BF16`, `FP16` |

---

## 4. Serving via Daemon Commands

You can start, stop, or switch models dynamically using the `ft daemon` client on port 4012:

```bash
# 1. Start Qwen3.6 MoE across 2 GPUs (TP=2)
ft daemon start Qwen/Qwen3.6-35B-A3B-FP8 --port 4012 -- --tp-size 2

# 2. Check engine health and status
ft daemon health
ft daemon status

# 3. Stream live logs
ft daemon logs

# 4. Switch to DeepSeek-V4 Flash
ft daemon switch deepseek-ai/DeepSeek-V4-Flash-0731 --port 4012 -- --moe-cache-auto

# 5. Stop the engine
ft daemon stop
```

---

## 5. Ready-to-Run Shell Scripts (`scripts/demo/l40-2x/`)

Pre-configured executable launch scripts are available in [`scripts/demo/l40-2x/`](../../../scripts/demo/l40-2x):

| Script | Model | Configuration |
|---|---|---|
| [`serve_qwen3_6_35b_moe.sh`](../../../scripts/demo/l40-2x/serve_qwen3_6_35b_moe.sh) | `Qwen/Qwen3.6-35B-A3B-FP8` | TP=2 across 2× L40 |
| [`serve_deepseek_v4_flash.sh`](../../../scripts/demo/l40-2x/serve_deepseek_v4_flash.sh) | `deepseek-ai/DeepSeek-V4-Flash-0731` | `--moe-cache-auto` |
| [`serve_gemma4_26b_moe.sh`](../../../scripts/demo/l40-2x/serve_gemma4_26b_moe.sh) | `nvidia/Gemma-4-26B-A4B-NVFP4` | TP=2 across 2× L40 |
| [`serve_glm_5_2_nvfp4.sh`](../../../scripts/demo/l40-2x/serve_glm_5_2_nvfp4.sh) | `zai-org/GLM-5.2-NVFP4` | `--moe-cache-auto` |
| [`serve_gpt_oss_120b.sh`](../../../scripts/demo/l40-2x/serve_gpt_oss_120b.sh) | `openai/gpt-oss-120b` | TP=2 across 2× L40 |
| [`serve_gpt_oss_20b.sh`](../../../scripts/demo/l40-2x/serve_gpt_oss_20b.sh) | `openai/gpt-oss-20b` | Single GPU |
| [`serve_qwen3_6_27b_dense.sh`](../../../scripts/demo/l40-2x/serve_qwen3_6_27b_dense.sh) | `Qwen/Qwen3.6-27B-FP8` | TP=2 across 2× L40 |
| [`serve_mistral_small_24b.sh`](../../../scripts/demo/l40-2x/serve_mistral_small_24b.sh) | `mistralai/Mistral-Small-3.1-24B-Instruct-2503` | TP=2 across 2× L40 |
| [`serve_llama3_1_8b.sh`](../../../scripts/demo/l40-2x/serve_llama3_1_8b.sh) | `meta-llama/Llama-3.1-8B-Instruct` | Single GPU |
| [`start_daemon.sh`](../../../scripts/demo/l40-2x/start_daemon.sh) | Supervisor Daemon | Port 4012 |

Example usage:
```bash
# Direct execution:
./scripts/demo/l40-2x/serve_qwen3_6_35b_moe.sh

# Or pass extra arguments:
./scripts/demo/l40-2x/serve_deepseek_v4_flash.sh --max-running-requests 8
```

