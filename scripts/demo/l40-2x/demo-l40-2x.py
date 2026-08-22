#!/usr/bin/env python3
"""FreeToken Dynamic Demo Runner.

Applies in-memory monkey patches for 2x NVIDIA L40 (sm_89) and forwards
commands to FreeToken without modifying any core repository code.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Setup paths
SCRIPT_DIR = Path(__file__).resolve().parent
# Supports both scripts/demo/l40-2x and scripts/demo-l40-2x
if (SCRIPT_DIR.parent.parent / "python").exists():
    REPO_ROOT = SCRIPT_DIR.parent.parent
elif (SCRIPT_DIR.parent.parent.parent / "python").exists():
    REPO_ROOT = SCRIPT_DIR.parent.parent.parent
else:
    REPO_ROOT = SCRIPT_DIR.parent

PYTHON_DIR = REPO_ROOT / "python"

if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))

# Ensure child processes inherit sitecustomize hook
existing_pypath = os.environ.get("PYTHONPATH", "")
os.environ["PYTHONPATH"] = f"{SCRIPT_DIR}:{PYTHON_DIR}:{existing_pypath}" if existing_pypath else f"{SCRIPT_DIR}:{PYTHON_DIR}"

# Apply in-memory patches
import importlib
try:
    pe = importlib.import_module("patch_engine-l40-2x")
except ImportError:
    import patch_engine as pe
pe.apply_all_patches()



def main():
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        # Direct test runner execution helper
        import subprocess
        test_script = REPO_ROOT / "tests" / "demo" / "l40-2x" / "test_runner-l40-2x.py"
        if not test_script.exists():
            test_script = REPO_ROOT / "tests" / "demo-l40-2x" / "test_runner-l40-2x.py"
        cmd = [sys.executable, str(test_script)] + sys.argv[2:]
        sys.exit(subprocess.call(cmd))

    # Forward all other commands (serve, daemon, eval, etc.) to FreeToken CLI
    from freetoken.cli import main as ft_main
    ft_main()


if __name__ == "__main__":
    main()
