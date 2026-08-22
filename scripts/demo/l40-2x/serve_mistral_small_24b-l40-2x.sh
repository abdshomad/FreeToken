#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"

if [ -f "$REPO_ROOT/.venv/bin/activate" ]; then
    source "$REPO_ROOT/.venv/bin/activate"
fi

PORT="${PORT:-4012}"
MODEL="mistralai/Mistral-Small-3.1-24B-Instruct-2503"
if [ $# -gt 0 ] && [[ "$1" != -* ]]; then
    MODEL="$1"
    shift
fi

echo "==> Starting FreeToken server for $MODEL on port $PORT (2x L40, TP=2)..."
exec python "$REPO_ROOT/scripts/demo/l40-2x/demo-l40-2x.py" serve --model "$MODEL" --port "$PORT" --tp-size 2 "$@"
