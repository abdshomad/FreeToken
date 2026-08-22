"""Automatic subprocess patch loader for FreeToken on 2x NVIDIA L40."""

import importlib

try:
    try:
        pe = importlib.import_module("patch_engine-l40-2x")
    except ImportError:
        import patch_engine as pe
    pe.apply_all_patches()
except Exception:
    pass

