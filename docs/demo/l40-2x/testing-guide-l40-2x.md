# FreeToken Demo Testing Guide

This guide details how to test model serving in **Demo Mode** using `scripts/demo/l40-2x/demo-l40-2x.py` and the automated 7-category evaluation test suite across GPU configurations (e.g. 2× NVIDIA L40).

---

## 1. Overview & Architecture

Demo mode enables running, serving, and verifying large open-weights models (MoE, FP8, NVFP4) using dynamic in-memory patches without altering any repository source code.

Key components:
- **`scripts/demo/l40-2x/demo-l40-2x.py`**: CLI forwarder and test dispatcher. Automatically configures `PYTHONPATH` so the subprocess bootstrap hook (`sitecustomize-l40-2x.py`) and memory/kernel patches (`patch_engine-l40-2x.py`) are active.
- **`scripts/demo/l40-2x/patch_engine-l40-2x.py`**: Contains runtime monkey-patches for CUDA/NCCL paths, memory synchronization across TP ranks, FP8/NVFP4 fallback execution on Ada Lovelace (`sm_89`), and Jinja chat templating.
- **`scripts/demo/l40-2x/sitecustomize-l40-2x.py`**: Intercepts Python startup in all spawned worker/scheduler child processes.
- **`tests/demo/l40-2x/test_runner-l40-2x.py`**: Automated evaluation suite executing 7 diverse benchmark queries and saving markdown & JSON reports.

---

## 2. Prerequisites & Environment

1. **Python Environment**:
   Ensure virtual environment is active or use `.venv/bin/python`:
   ```bash
   source .venv/bin/activate
   ```

2. **Hugging Face Token (Optional / If Required)**:
   If using gated models, store tokens in `.secrets/.env.demo`:
   ```env
   HF_TOKEN=hf_your_token_here
   ```

3. **Background Daemon Supervisor**:
   Start the FreeToken daemon on port 1900:
   ```bash
   .venv/bin/python scripts/demo/l40-2x/demo-l40-2x.py daemon --port 1900
   ```

---

## 3. Running Model Evaluation Tests

### Step 1: Switch the Daemon to the Target Model
Use `demo-l40-2x.py daemon switch` to start serving the model on port `4012`:

```bash
# Example 1: Qwen3.6-35B-A3B-FP8
python scripts/demo/l40-2x/demo-l40-2x.py daemon switch Qwen/Qwen3.6-35B-A3B-FP8 \
  --port 4012 -- --dummy-weight --moe-cache-auto --attention-backend triton

# Example 2: DeepSeek-V4-Flash-0731
python scripts/demo/l40-2x/demo-l40-2x.py daemon switch deepseek-ai/DeepSeek-V4-Flash-0731 \
  --port 4012 -- --dummy-weight --moe-cache-size 256 --disable-moe-prefill-overlap \
  --num-pages 64 --max-running-req 2 --cuda-graph-max-bs 0 --attention-backend auto

# Example 3: Gemma-4-26B-A4B-NVFP4
python scripts/demo/l40-2x/demo-l40-2x.py daemon switch nvidia/Gemma-4-26B-A4B-NVFP4 \
  --port 4012 -- --dummy-weight --moe-cache-auto --attention-backend triton
```

### Step 2: Check Daemon & Server Health
Verify the model is initialized and serving:
```bash
# Check daemon supervisor status
python scripts/demo/demo.py daemon status

# Check HTTP inference server health
curl -s http://127.0.0.1:4012/health
```

### Step 3: Run the 7 Benchmark Test Queries

You can execute the pre-configured test shell scripts directly:
```bash
# Test single model:
./scripts/demo/l40-2x/test_qwen3_6_35b_moe-l40-2x.sh
./scripts/demo/l40-2x/test_deepseek_v4_flash-l40-2x.sh
./scripts/demo/l40-2x/test_gemma4_26b_moe-l40-2x.sh

# Or run the complete automated suite across all 3 models:
./scripts/demo/l40-2x/test_all_top3-l40-2x.sh
```

Or execute manually via `demo.py test`:

```bash
# Format:
.venv/bin/python scripts/demo/demo.py test \
  --model <MODEL_NAME> \
  --url http://127.0.0.1:4012 \
  --output-dir tests/demo/<GPU_CONFIG>/<MODEL_DIR>

# Examples:
.venv/bin/python scripts/demo/demo.py test \
  --model Qwen3.6-35B-A3B-FP8 \
  --url http://127.0.0.1:4012 \
  --output-dir tests/demo/l40-2x/qwen3.6-35b-moe

.venv/bin/python scripts/demo/demo.py test \
  --model DeepSeek-V4-Flash-0731 \
  --url http://127.0.0.1:4012 \
  --output-dir tests/demo/l40-2x/deepseek-v4-flash

.venv/bin/python scripts/demo/demo.py test \
  --model Gemma-4-26B-A4B-NVFP4 \
  --url http://127.0.0.1:4012 \
  --output-dir tests/demo/l40-2x/gemma-4-26b-moe
```

---

## 4. Test Queries Benchmark Suite

The test suite exercises 7 standard capabilities:

| # | Test Category | Description & Scope |
|---|---|---|
| **1** | **Architecture & Knowledge** | MoE routing vs dense transformer architecture concepts |
| **2** | **Algorithm & Coding** | Two Sum problem in Python with $O(n)$ hash map |
| **3** | **Multi-Step Reasoning & Math** | Multi-pipe tank filling rate calculation |
| **4** | **System Design** | Distributed API rate limiter with Redis Token Bucket |
| **5** | **Creative & Communication** | Team announcement email on project milestones |
| **6** | **Calculus & Analysis** | Derivation of $f(x) = x^3 \ln(x)$ with product rule |
| **7** | **Structured JSON Extraction** | Extracting schema-conforming entities from unstructured text |

---

## 5. Output Artifacts Structure

Test outputs are organized hierarchically by GPU configuration and model family under `tests/demo/`:

```
tests/demo/l40-2x/
├── qwen3.6-35b-moe/
│   ├── query_1.md ... query_7.md         # Individual markdown test files with full AI answers
│   ├── query_1_result.json ... .json     # Detailed latency, token usage, and payload JSONs
│   └── summary_report.md                 # Unified evaluation summary report
├── deepseek-v4-flash/
│   ├── query_1.md ... query_7.md
│   ├── query_1_result.json ... .json
│   └── summary_report.md
└── gemma-4-26b-moe/
    ├── query_1.md ... query_7.md
    ├── query_1_result.json ... .json
    └── summary_report.md
```

Each `query_X.md` file contains:
- Model metadata, test category, timestamp, and status (`PASSED`/`FAILED`)
- Generation latency in seconds and token usage stats (`prompt_tokens`, `completion_tokens`, `total_tokens`)
- Exact Prompt submitted
- Full AI Answer received from the server
