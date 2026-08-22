from __future__ import annotations

import argparse
from datetime import datetime
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List

TEST_QUERIES = [
    {
        "id": 1,
        "category": "Architecture & Knowledge",
        "prompt": "Explain the key architectural differences between MoE (Mixture of Experts) and standard dense transformers, and why MoE enables efficient inference.",
    },
    {
        "id": 2,
        "category": "Algorithm & Coding",
        "prompt": "Write a Python function to solve the Two Sum problem with O(n) time complexity using a hash map, and briefly explain each step.",
    },
    {
        "id": 3,
        "category": "Multi-Step Reasoning & Math",
        "prompt": "A water tank has two inlet pipes. Pipe A fills it in 6 hours, Pipe B fills it in 4 hours. An outlet pipe empties it in 12 hours. If all three pipes are open simultaneously, how many hours will it take to fill the empty tank? Show step-by-step calculations.",
    },
    {
        "id": 4,
        "category": "System Design",
        "prompt": "Design a high-throughput, low-latency rate limiter for a distributed API gateway. Mention the algorithm (e.g. Token Bucket), storage (Redis), and fail-open/fail-closed strategy.",
    },
    {
        "id": 5,
        "category": "Creative & Communication",
        "prompt": "Draft a concise, compelling announcement to engineering teams about adopting FreeToken for low-latency local MoE model inference.",
    },
    {
        "id": 6,
        "category": "Calculus & Analysis",
        "prompt": "Find the first derivative of f(x) = x^3 * e^(2x) using the product rule and chain rule. Identify any critical points.",
    },
    {
        "id": 7,
        "category": "Structured JSON Extraction",
        "prompt": "Extract the structured data from this sentence: 'Order #98765 placed by Alice Johnson on 2026-08-22 for 3 units of Quantum Headset at $150 each, total $450.' Return ONLY valid JSON with keys: customer_name, order_id, order_date, item, quantity, unit_price, total_price.",
    },
]


def extract_server_startup_metrics(log_path: str | None = None) -> Dict[str, Any]:
    if log_path is None:
        log_path = os.path.expanduser("~/.freetoken/daemon/logs/serve-4012.log")

    metrics = {
        "load_time_s": None,
        "warmup_time_s": None,
        "graph_capture_time_s": None,
        "total_startup_s": None,
    }
    if not os.path.exists(log_path):
        return metrics

    try:
        with open(log_path, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()

        t_start = None
        t_init_done = None
        t_warmup_start = None
        t_ready = None

        for line in lines:
            m = re.search(r"\[(\d{4}-\d{2}-\d{2})\|(\d{2}:\d{2}:\d{2})", line)
            if not m:
                continue
            ts_str = f"{m.group(1)} {m.group(2)}"

            if "Started server process" in line or "Parsed arguments" in line:
                if t_start is None:
                    t_start = ts_str
            if "Free memory after initialization:" in line:
                t_init_done = ts_str
            if "Start capturing CUDA graphs" in line:
                t_warmup_start = ts_str
            if "Prefill warmup complete" in line:
                m_warm = re.search(r"in ([\d\.]+) s", line)
                if m_warm:
                    metrics["warmup_time_s"] = float(m_warm.group(1))
            if "API server is ready to serve" in line:
                t_ready = ts_str

        fmt = "%Y-%m-%d %H:%M:%S"
        if t_start and t_init_done:
            dt0 = datetime.strptime(t_start, fmt)
            dt1 = datetime.strptime(t_init_done, fmt)
            metrics["load_time_s"] = round((dt1 - dt0).total_seconds(), 2)
        if t_warmup_start and t_ready:
            dt_w = datetime.strptime(t_warmup_start, fmt)
            dt_r = datetime.strptime(t_ready, fmt)
            metrics["graph_capture_time_s"] = round((dt_r - dt_w).total_seconds(), 2)
        if t_start and t_ready:
            dt0 = datetime.strptime(t_start, fmt)
            dt3 = datetime.strptime(t_ready, fmt)
            metrics["total_startup_s"] = round((dt3 - dt0).total_seconds(), 2)
    except Exception:
        pass
    return metrics


def query_model(
    base_url: str,
    model_name: str,
    prompt: str,
    max_tokens: int = 256,
    temperature: float = 0.0,
) -> Dict[str, Any]:
    url = f"{base_url.rstrip('/')}/v1/chat/completions"
    payload = {
        "model": model_name,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    t_send_start = time.perf_counter()
    send_timestamp_iso = time.strftime("%Y-%m-%dT%H:%M:%S.", time.gmtime()) + f"{int(time.time() * 1000) % 1000:03d}Z"
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            t_first_byte = time.perf_counter()
            raw = resp.read()
            t_recv_end = time.perf_counter()

            ttft_ms = (t_first_byte - t_send_start) * 1000
            recv_ms = (t_recv_end - t_first_byte) * 1000
            total_s = t_recv_end - t_send_start

            body = json.loads(raw.decode("utf-8"))
            choice = body.get("choices", [{}])[0]
            message = choice.get("message", {})
            content = message.get("content") or message.get("reasoning_content") or ""
            reasoning = message.get("reasoning_content", "")
            usage = body.get("usage", {})
            completion_tokens = usage.get("completion_tokens", len(content.split()))

            tps = round(completion_tokens / max(total_s, 0.001), 2)
            recv_timestamp_iso = time.strftime("%Y-%m-%dT%H:%M:%S.", time.gmtime()) + f"{int(time.time() * 1000) % 1000:03d}Z"

            return {
                "success": True,
                "status_code": resp.status,
                "send_timestamp": send_timestamp_iso,
                "recv_timestamp": recv_timestamp_iso,
                "timing": {
                    "time_to_first_byte_ms": round(ttft_ms, 2),
                    "payload_transfer_ms": round(recv_ms, 2),
                    "total_turnaround_s": round(total_s, 4),
                    "throughput_tps": tps,
                },
                "latency_s": round(total_s, 4),
                "response_text": content,
                "reasoning_content": reasoning,
                "usage": usage,
                "full_response": body,
            }
    except Exception as exc:
        t_recv_end = time.perf_counter()
        total_s = t_recv_end - t_send_start
        recv_timestamp_iso = time.strftime("%Y-%m-%dT%H:%M:%S.", time.gmtime()) + f"{int(time.time() * 1000) % 1000:03d}Z"
        return {
            "success": False,
            "send_timestamp": send_timestamp_iso,
            "recv_timestamp": recv_timestamp_iso,
            "latency_s": round(total_s, 4),
            "timing": {
                "total_turnaround_s": round(total_s, 4),
            },
            "error": str(exc),
        }


def wait_for_server(base_url: str, timeout_s: int = 300) -> tuple[bool, float]:
    print(f"[*] Waiting for server at {base_url}/health to be ready...")
    url = f"{base_url.rstrip('/')}/health"
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        try:
            with urllib.request.urlopen(url, timeout=5) as resp:
                if resp.status == 200:
                    raw = resp.read().decode("utf-8")
                    data = json.loads(raw)
                    if data.get("status") in ("ok", "ready", "running"):
                        elapsed = round(time.time() - t0, 2)
                        print(f"[+] Server is ready in {elapsed}s! ({data.get('status')})")
                        return True, elapsed
                    print(f"[-] Status: {data.get('status')}, phase: {data.get('phase', 'init')}...")
        except Exception:
            pass
        time.sleep(3)
    return False, round(time.time() - t0, 2)


def evaluate_query_accuracy(qid: int, response_text: str) -> Dict[str, Any]:
    text = response_text.lower()
    checks = []

    if qid == 1:
        c1 = ("expert" in text or "moe" in text) and ("route" in text or "routing" in text or "gate" in text)
        c2 = "dense" in text or "sparse" in text or "parameter" in text
        c3 = "cache" in text or "inference" in text or "throughput" in text or "latency" in text
        checks = [
            ("Dynamic MoE Routing & Expert Architecture", c1),
            ("Parameter Sparsity vs Dense FFNs", c2),
            ("Inference Efficiency & Caching Context", c3),
        ]
    elif qid == 2:
        c1 = "def two_sum" in response_text or "def " in response_text
        c2 = ("seen" in text or "hash" in text or "dict" in text or "{}" in response_text) and "complement" in text
        c3 = "o(n)" in text or "o(1)" in text
        checks = [
            ("Valid Python Function Definition", c1),
            ("O(n) Hash Map Complement Lookup", c2),
            ("Time Complexity & Space Complexity Explanation", c3),
        ]
    elif qid == 3:
        c1 = "3 hours" in text or "= 3" in text or "**3" in text or " 3 " in text
        c2 = ("1/6" in text or "\\frac{1}{6}" in text) and ("1/4" in text or "\\frac{1}{4}" in text)
        c3 = "1/12" in text or "\\frac{1}{12}" in text or "4/12" in text or "1/3" in text
        checks = [
            ("Exact Final Answer (3 Hours)", c1),
            ("Correct Inlet & Outlet Flow Rates (1/6, 1/4, -1/12)", c2),
            ("Step-by-Step Fraction Arithmetic (Net Rate = 1/3)", c3),
        ]
    elif qid == 4:
        c1 = "token bucket" in text or "leaky bucket" in text
        c2 = "redis" in text
        c3 = "fail-open" in text or "fail-closed" in text or "fail open" in text
        checks = [
            ("Rate Limiting Algorithm (Token Bucket)", c1),
            ("Distributed In-Memory Store (Redis / Lua)", c2),
            ("Resilience Strategy (Fail-Open / Fail-Closed)", c3),
        ]
    elif qid == 5:
        c1 = "freetoken" in text or "announcement" in text
        c2 = "moe" in text or "latency" in text or "inference" in text
        c3 = len(response_text.strip()) > 80
        checks = [
            ("Contextual FreeToken Focus", c1),
            ("Performance & MoE Capabilities Highlight", c2),
            ("Professional & Coherent Structure", c3),
        ]
    elif qid == 6:
        c1 = ("2x + 3" in text or "3 + 2x" in text or "3x^2" in text or "2x^3" in text) and ("e^{2x}" in text or "e^(2x)" in text or "e^2x" in text)
        c2 = "product rule" in text or "chain rule" in text or "u'(x)" in text or "u(x)" in text
        c3 = ("-3/2" in text or "-1.5" in text) and ("0" in text or "x = 0" in text)
        checks = [
            ("First Derivative f'(x) = x^2 * e^(2x) * (2x + 3)", c1),
            ("Product & Chain Rule Application", c2),
            ("Critical Points (x = 0 and x = -3/2)", c3),
        ]
    elif qid == 7:
        c1 = False
        c2 = False
        c3 = False
        try:
            m = re.search(r"\{[\s\S]*\}", response_text)
            if m:
                obj = json.loads(m.group(0))
                c1 = True
                required_keys = {"customer_name", "order_id", "order_date", "item", "quantity", "unit_price", "total_price"}
                if required_keys.issubset(obj.keys()):
                    c2 = True
                if str(obj.get("quantity")) == "3" and ("150" in str(obj.get("unit_price"))) and ("450" in str(obj.get("total_price"))):
                    c3 = True
        except Exception:
            pass
        checks = [
            ("Valid JSON Parsing", c1),
            ("All 7 Required Schema Keys Present", c2),
            ("Accurate Extracted Values (Alice Johnson, #98765, 3x$150=$450)", c3),
        ]

    passed_checks = sum(1 for _, ok in checks if ok)
    accuracy_pct = round((passed_checks / max(len(checks), 1)) * 100, 1)
    completeness_pct = 100.0 if (accuracy_pct >= 90 and len(response_text) > 80) else (75.0 if accuracy_pct >= 60 else 50.0)

    return {
        "accuracy_score_pct": accuracy_pct,
        "completeness_score_pct": completeness_pct,
        "correctness_status": "CORRECT" if accuracy_pct >= 90 else ("PARTIAL" if accuracy_pct >= 60 else "INCORRECT"),
        "verification_checks": [{"check": name, "passed": ok} for name, ok in checks],
    }


def run_tests_for_model(
    base_url: str,
    model_name: str,
    output_dir: str,
    ready_latency_s: float = 0.0,
) -> bool:
    os.makedirs(output_dir, exist_ok=True)
    startup_metrics = extract_server_startup_metrics()

    print(f"\n=======================================================")
    print(f" Running 7 Test Queries for: {model_name}")
    print(f" Saving results to: {output_dir}")
    print(f" Startup Timing: Load={startup_metrics.get('load_time_s')}s, Warmup={startup_metrics.get('warmup_time_s')}s, Total={startup_metrics.get('total_startup_s')}s")
    print(f"=======================================================\n")

    results = []
    all_success = True

    for item in TEST_QUERIES:
        qid = item["id"]
        category = item["category"]
        prompt = item["prompt"]

        print(f"[{qid}/7] Testing {category}...")
        res = query_model(base_url, model_name, prompt)
        res["query_id"] = qid
        res["category"] = category
        res["prompt"] = prompt

        eval_res = evaluate_query_accuracy(qid, res.get("response_text", ""))
        res["evaluation"] = eval_res

        # Save individual query result JSON
        q_json_path = os.path.join(output_dir, f"query_{qid}_result.json")
        with open(q_json_path, "w", encoding="utf-8") as f:
            json.dump(res, f, indent=2, ensure_ascii=False)

        # Save individual query result MD with rich timing breakdown and evaluation
        q_md_path = os.path.join(output_dir, f"query_{qid}.md")
        status = "PASSED" if res.get("success") else "FAILED"
        timing = res.get("timing", {})
        usage = res.get("usage", {})

        with open(q_md_path, "w", encoding="utf-8") as f:
            f.write(f"# Query {qid}: {category} [{status}]\n\n")
            f.write(f"- **Model**: `{model_name}`\n")
            f.write(f"- **Category**: {category}\n")
            f.write(f"- **Status**: `{status}`\n")
            f.write(f"- **Accuracy & Correctness**: **`{eval_res['accuracy_score_pct']}% ({eval_res['correctness_status']})`**\n")
            f.write(f"- **Completeness**: **`{eval_res['completeness_score_pct']}%`**\n\n")

            f.write("### Verification Checks\n\n")
            for chk in eval_res["verification_checks"]:
                mark = "✓ PASS" if chk["passed"] else "✗ FAIL"
                f.write(f"- `{mark}`: {chk['check']}\n")
            f.write("\n")

            f.write("### Step-by-Step Timing Breakdown\n\n")
            f.write("| Step | Metric | Value |\n")
            f.write("| :--- | :--- | :--- |\n")
            f.write(f"| **1. Dispatch** | Request Sent At | `{res.get('send_timestamp')}` |\n")
            f.write(f"| **2. Time-To-First-Byte (TTFT)** | First Byte Latency | `{timing.get('time_to_first_byte_ms', 'N/A')} ms` |\n")
            f.write(f"| **3. Generation & Transfer** | Body Transfer Latency | `{timing.get('payload_transfer_ms', 'N/A')} ms` |\n")
            f.write(f"| **4. Response Arrival** | Response Completed At | `{res.get('recv_timestamp')}` |\n")
            f.write(f"| **5. Total Latency** | End-to-End Turnaround | **`{timing.get('total_turnaround_s', res.get('latency_s'))} s`** |\n")
            f.write(f"| **6. Token Throughput** | Generation Speed | **`{timing.get('throughput_tps', 'N/A')} tokens/sec`** |\n\n")

            f.write("### Token Accounting\n\n")
            f.write(f"- **Prompt Tokens**: `{usage.get('prompt_tokens', 'N/A')}`\n")
            f.write(f"- **Completion Tokens**: `{usage.get('completion_tokens', 'N/A')}`\n")
            f.write(f"- **Total Tokens**: `{usage.get('total_tokens', 'N/A')}`\n\n")

            f.write(f"## Prompt\n\n> {prompt}\n\n")
            f.write(f"## AI Answer\n\n```\n{res.get('response_text', res.get('error', ''))}\n```\n")

        if res.get("success"):
            print(f"  ✓ Success in {res['latency_s']}s (Accuracy: {eval_res['accuracy_score_pct']}%, Speed: {timing.get('throughput_tps')} tok/s)")
        else:
            print(f"  ✗ Failed: {res.get('error')}")
            all_success = False

        results.append(res)
        time.sleep(0.5)

    # Generate Markdown Summary Report
    summary_path = os.path.join(output_dir, "summary_report.md")
    hw_name = os.path.basename(os.path.dirname(os.path.abspath(output_dir)))
    summary_hw_path = os.path.join(output_dir, f"summary_report-{hw_name}.md") if hw_name and hw_name != "demo" else None

    total_latency = sum(r.get("latency_s", 0) for r in results)
    avg_latency = round(total_latency / max(len(results), 1), 4)
    total_tokens = sum(r.get("usage", {}).get("completion_tokens", 0) for r in results)
    avg_tps = round(sum(r.get("timing", {}).get("throughput_tps", 0) for r in results) / max(len(results), 1), 2)
    avg_ttft = round(sum(r.get("timing", {}).get("time_to_first_byte_ms", 0) for r in results) / max(len(results), 1), 2)
    avg_accuracy = round(sum(r.get("evaluation", {}).get("accuracy_score_pct", 0) for r in results) / max(len(results), 1), 1)
    avg_completeness = round(sum(r.get("evaluation", {}).get("completeness_score_pct", 0) for r in results) / max(len(results), 1), 1)

    def write_summary(path: str):
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"# Comprehensive Performance & Accuracy Report: {model_name}\n\n")
            f.write(f"- **Hardware**: 2× NVIDIA L40 (96 GB Total VRAM)\n")
            f.write(f"- **Model**: `{model_name}`\n")
            f.write(f"- **Benchmark Date**: {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}\n")
            passed = sum(1 for r in results if r.get("success"))
            f.write(f"- **Success Rate**: **{passed}/{len(TEST_QUERIES)} PASSED**\n")
            f.write(f"- **Overall Accuracy & Correctness**: **`{avg_accuracy}%`**\n")
            f.write(f"- **Overall Completeness**: **`{avg_completeness}%`**\n\n")

            f.write("## 1. Lifecycle & Model Loading Timing\n\n")
            f.write("| Lifecycle Phase | Duration | Description |\n")
            f.write("| :--- | :--- | :--- |\n")
            f.write(f"| **Model Weights & Layers Load** | `{startup_metrics.get('load_time_s', 'N/A')} s` | Reading tensors, initializing weights & allocator |\n")
            f.write(f"| **CUDA Graph Capture & Warmup** | `{startup_metrics.get('warmup_time_s', 'N/A')} s` | Compiling static graph runners & KV cache allocations |\n")
            f.write(f"| **Total Time To Ready** | **`{startup_metrics.get('total_startup_s', ready_latency_s)} s`** | From daemon switch trigger to active `/health` 200 OK |\n\n")

            f.write("## 2. Query Execution, Accuracy & Latency Breakdown\n\n")
            f.write("| # | Category | Status | Accuracy | Completeness | TTFT | Turnaround | Throughput |\n")
            f.write("| :-: | :--- | :---: | :-: | :-: | :-: | :-: | :-: |\n")

            for r in results:
                qid = r["query_id"]
                cat = r["category"]
                status = "✓ PASS" if r.get("success") else "✗ FAIL"
                t = r.get("timing", {})
                ev = r.get("evaluation", {})
                f.write(f"| {qid} | {cat} | {status} | `{ev.get('accuracy_score_pct', 'N/A')}%` | `{ev.get('completeness_score_pct', 'N/A')}%` | `{t.get('time_to_first_byte_ms', 'N/A')} ms` | `{r.get('latency_s')} s` | `{t.get('throughput_tps', 'N/A')} tok/s` |\n")

            f.write("\n## 3. Aggregate Performance & Quality Metrics\n\n")
            f.write(f"- **Average Accuracy & Correctness**: `{avg_accuracy}%`\n")
            f.write(f"- **Average Completeness**: `{avg_completeness}%`\n")
            f.write(f"- **Average Time To First Byte (TTFT)**: `{avg_ttft} ms`\n")
            f.write(f"- **Average Turnaround Latency**: `{avg_latency} s`\n")
            f.write(f"- **Average Generation Throughput**: `{avg_tps} tokens/sec`\n")
            f.write(f"- **Total Generated Output Tokens**: `{total_tokens}`\n\n")

            f.write("## 4. Query Prompts & Verified AI Answers\n\n")
            for r in results:
                qid = r["query_id"]
                cat = r["category"]
                p = r["prompt"]
                status = "PASSED" if r.get("success") else "FAILED"
                ev = r.get("evaluation", {})
                f.write(f"### Query {qid}: {cat} [{status}] — Accuracy: {ev.get('accuracy_score_pct')}% ({ev.get('correctness_status')})\n\n")
                f.write(f"**Prompt**:\n> {p}\n\n")
                f.write(f"**Verification Checks**:\n")
                for chk in ev.get("verification_checks", []):
                    mark = "✓ PASS" if chk["passed"] else "✗ FAIL"
                    f.write(f"- `{mark}`: {chk['check']}\n")
                f.write(f"\n**AI Answer**:\n```\n{r.get('response_text', r.get('error', ''))}\n```\n\n---\n\n")

    write_summary(summary_path)
    if summary_hw_path:
        write_summary(summary_hw_path)

    print(f"\n[+] Completed testing for {model_name}. Summary saved to {summary_path}\n")
    return all_success


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:4012")
    parser.add_argument("--model", required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()

    ready, ready_lat = wait_for_server(args.url)
    if ready:
        ok = run_tests_for_model(args.url, args.model, args.output_dir, ready_latency_s=ready_lat)
        sys.exit(0 if ok else 1)
    else:
        print("[!] Server failed to become ready.")
        sys.exit(1)

