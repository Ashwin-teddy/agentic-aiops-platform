"""Pytest configuration: make the `app` package importable without setting
PYTHONPATH=backend so `pytest` works out of the box from the repo root."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "backend"))
