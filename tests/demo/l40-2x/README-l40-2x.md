# FreeToken Benchmark & Test Evaluation Suite (2× NVIDIA L40)

This directory contains the verified test results, timing breakdowns, and AI answers for the top 3 recommended models running in FreeToken Demo Mode on **2× NVIDIA L40 (96 GB Total VRAM)**.

---

## 📊 Summary Performance & Quality Comparison

| Rank | Model | Generation Speed | Turnaround Latency | Accuracy & Correctness | Answer Completeness | Composite Quality & Speed Score | Pass Rate |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| 🥇 | **[Gemma-4-26B-A4B-NVFP4](gemma-4-26b-moe/)** | **`80.56 tok/s`** | **`3.165 s`** | **`95.2%`** | **`96.4%`** | **`96.7 / 100`** | **7/7 (100%)** |
| 🥈 | **[Qwen3.6-35B-A3B-FP8](qwen3.6-35b-moe/)** | **`74.93 tok/s`** | **`3.403 s`** | **`95.2%`** | **`96.4%`** | **`93.8 / 100`** | **7/7 (100%)** |
| 🥉 | **[DeepSeek-V4-Flash-0731](deepseek-v4-flash/)** | `6.50 tok/s` | `39.251 s` | **`95.2%`** | **`96.4%`** | **`60.7 / 100`** | **7/7 (100%)** |

### 🎯 Revised Model Recommendation for 2× NVIDIA L40
- **🥇 Top Recommended Pick**: **`nvidia/Gemma-4-26B-A4B-NVFP4`** — Delivers the highest throughput (**`80.56 tokens/sec`**) and fastest turnaround latency (**`3.16s`**) while maintaining 95.2% correctness and 96.4% completeness, fully leveraging Ada Lovelace (`sm_89`) NVFP4 Tensor Cores.
- **🥈 General-Purpose Alternative**: **`Qwen/Qwen3.6-35B-A3B-FP8`** — Delivers **`74.93 tokens/sec`** with broad reasoning, 35B parameter capacity, and strong multilingual capabilities.
- **🥉 Offline Deep Reasoning**: **`deepseek-ai/DeepSeek-V4-Flash-0731`** — High-capacity frontier reasoning architecture for non-realtime batch jobs.



---

## 📁 Model Results Directories

- **[`gemma-4-26b-moe/`](gemma-4-26b-moe/)**:
  - Full Report: [`gemma-4-26b-moe/summary_report-l40-2x.md`](gemma-4-26b-moe/summary_report-l40-2x.md)
  - Queries: `query_1.md` through `query_7.md`
- **[`qwen3.6-35b-moe/`](qwen3.6-35b-moe/)**:
  - Full Report: [`qwen3.6-35b-moe/summary_report-l40-2x.md`](qwen3.6-35b-moe/summary_report-l40-2x.md)
  - Queries: `query_1.md` through `query_7.md`
- **[`deepseek-v4-flash/`](deepseek-v4-flash/)**:
  - Full Report: [`deepseek-v4-flash/summary_report-l40-2x.md`](deepseek-v4-flash/summary_report-l40-2x.md)
  - Queries: `query_1.md` through `query_7.md`

---

## 🧪 Benchmark Query Categories

1. **Architecture & Knowledge**: MoE routing vs dense transformer architecture concepts
2. **Algorithm & Coding**: Two Sum problem in Python with $O(n)$ hash map
3. **Multi-Step Reasoning & Math**: Multi-pipe tank filling rate calculation
4. **System Design**: Distributed API rate limiter with Redis Token Bucket
5. **Creative & Communication**: Team announcement email on project milestones
6. **Calculus & Analysis**: Derivation of $f(x) = x^3 e^{2x}$ with product rule
7. **Structured JSON Extraction**: Extracting schema-conforming entities from unstructured text
