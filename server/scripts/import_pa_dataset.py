#!/usr/bin/env python3
"""Punjabi dataset import. Same tool as import_dataset.py with --lang pa.

    python server/scripts/import_pa_dataset.py [--translate] [--write]

--translate asks Sarvam Translate (en-IN -> pa-IN, needs SARVAM_API_KEY, developer machine only)
for a candidate Punjabi sentence for each broken row, cached in data/source/pa_mt_cache.json.
A Punjabi reader then fixes final_pa in data/source/pa_review.csv and ticks ok.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from import_dataset import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main(["--lang", "pa", *sys.argv[1:]]))
