# Query 7: Structured JSON Extraction [PASSED]

- **Model**: `DeepSeek-V4-Flash-0731`
- **Category**: Structured JSON Extraction
- **Status**: `PASSED`
- **Accuracy & Correctness**: **`100.0% (CORRECT)`**
- **Completeness**: **`100.0%`**

### Verification Checks

- `✓ PASS`: Valid JSON Parsing
- `✓ PASS`: All 7 Required Schema Keys Present
- `✓ PASS`: Accurate Extracted Values (Alice Johnson, #98765, 3x$150=$450)

### Step-by-Step Timing Breakdown

| Step | Metric | Value |
| :--- | :--- | :--- |
| **1. Dispatch** | Request Sent At | `2026-08-22T15:21:20.367Z` |
| **2. Time-To-First-Byte (TTFT)** | First Byte Latency | `38383.08 ms` |
| **3. Generation & Transfer** | Body Transfer Latency | `0.09 ms` |
| **4. Response Arrival** | Response Completed At | `2026-08-22T15:21:58.750Z` |
| **5. Total Latency** | End-to-End Turnaround | **`38.3832 s`** |
| **6. Token Throughput** | Generation Speed | **`6.64 tokens/sec`** |

### Token Accounting

- **Prompt Tokens**: `91`
- **Completion Tokens**: `255`
- **Total Tokens**: `346`

## Prompt

> Extract the structured data from this sentence: 'Order #98765 placed by Alice Johnson on 2026-08-22 for 3 units of Quantum Headset at $150 each, total $450.' Return ONLY valid JSON with keys: customer_name, order_id, order_date, item, quantity, unit_price, total_price.

## AI Answer

```
```json
{
  "customer_name": "Alice Johnson",
  "order_id": "98765",
  "order_date": "2026-08-22",
  "item": "Quantum Headset",
  "quantity": 3,
  "unit_price": 150.0,
  "total_price": 450.0
}
```
```
