#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"

if [ -f "$REPO_ROOT/.venv/bin/activate" ]; then
    source "$REPO_ROOT/.venv/bin/activate"
fi

PORT="${PORT:-4012}"
MODEL="DeepSeek-V4-Flash-0731"
OUTPUT_DIR="${OUTPUT_DIR:-$REPO_ROOT/tests/demo/l40-2x/deepseek-v4-flash}"

echo "==> Running 7 benchmark tests for $MODEL on port $PORT..."
exec python "$REPO_ROOT/scripts/demo/l40-2x/demo-l40-2x.py" test --model "$MODEL" --url "http://127.0.0.1:$PORT" --output-dir "$OUTPUT_DIR" "$@"
