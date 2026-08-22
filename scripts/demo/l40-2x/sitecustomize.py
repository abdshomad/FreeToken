"""Standard Python sitecustomize hook for FreeToken on 2x NVIDIA L40.

Delegates immediately to sitecustomize-l40-2x.py.
"""
import importlib

try:
    importlib.import_module("sitecustomize-l40-2x")
except Exception:
    pass
