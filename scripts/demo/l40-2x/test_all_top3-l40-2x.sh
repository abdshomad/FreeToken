#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"

if [ -f "$REPO_ROOT/.venv/bin/activate" ]; then
    source "$REPO_ROOT/.venv/bin/activate"
fi

PORT="${PORT:-4012}"

echo "=========================================================="
echo " 🚀 Testing All Top 3 Models on 2x NVIDIA L40 (Port $PORT)"
echo "=========================================================="

echo "==> [1/3] Switching to Gemma-4-26B-A4B-NVFP4..."
python "$REPO_ROOT/scripts/demo/l40-2x/demo-l40-2x.py" daemon switch nvidia/Gemma-4-26B-A4B-NVFP4 --port "$PORT" -- --dummy-weight --moe-cache-auto --attention-backend triton
"$SCRIPT_DIR/test_gemma4_26b_moe-l40-2x.sh"

echo "==> [2/3] Switching to Qwen3.6-35B-A3B-FP8..."
python "$REPO_ROOT/scripts/demo/l40-2x/demo-l40-2x.py" daemon switch Qwen/Qwen3.6-35B-A3B-FP8 --port "$PORT" -- --dummy-weight --moe-cache-auto --attention-backend triton
"$SCRIPT_DIR/test_qwen3_6_35b_moe-l40-2x.sh"

echo "==> [3/3] Switching to DeepSeek-V4-Flash-0731..."
python "$REPO_ROOT/scripts/demo/l40-2x/demo-l40-2x.py" daemon switch deepseek-ai/DeepSeek-V4-Flash-0731 --port "$PORT" -- --dummy-weight --moe-cache-size 256 --disable-moe-prefill-overlap --num-pages 64 --max-running-req 2 --cuda-graph-max-bs 0 --attention-backend auto
"$SCRIPT_DIR/test_deepseek_v4_flash-l40-2x.sh"

echo "=========================================================="
echo " ✅ Successfully tested all top 3 models on 2x NVIDIA L40!"
echo "=========================================================="
