#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"

if [ -f "$REPO_ROOT/.venv/bin/activate" ]; then
    source "$REPO_ROOT/.venv/bin/activate"
fi

PORT="${PORT:-4012}"

echo "==> Starting FreeToken daemon on port $PORT..."
exec python "$REPO_ROOT/scripts/demo/l40-2x/demo-l40-2x.py" daemon --port "$PORT" "$@"
