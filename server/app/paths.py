"""Locate the repo's data/ folder in both layouts.

Repo:    <root>/server/app/paths.py  ->  <root>/data
Docker:  /app/app/paths.py           ->  /app/data
"""
from __future__ import annotations

from pathlib import Path

_HERE = Path(__file__).resolve()
_CANDIDATES = [_HERE.parents[1] / "data", _HERE.parents[2] / "data"]

DATA_DIR: Path = next((p for p in _CANDIDATES if p.exists()), _CANDIDATES[-1])
ASSETS_DIR: Path = _HERE.parent / "assets"
