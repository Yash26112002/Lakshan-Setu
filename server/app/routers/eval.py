"""GET /api/eval: the accuracy report shown on the /eval page.

Two places are tried, in this order:
  1. var/eval.json         a fresh run on this machine (python server/scripts/run_eval.py); never pushed or shipped
  2. data/eval/eval_report.json   the copy that is committed and shipped, so a new deployment has a report too
                           (refresh it with: python server/scripts/run_eval.py --publish)
Returns 404 only if neither exists.
"""
from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

router = APIRouter()

_CANDIDATE_VAR_DIRS = [
    Path(__file__).parents[1] / "var",
    Path(__file__).parents[2] / "var",
    Path(__file__).parents[3] / "var",
]
_VAR_DIR = next((p for p in _CANDIDATE_VAR_DIRS if p.exists()), _CANDIDATE_VAR_DIRS[0])
_EVAL_FILE = _VAR_DIR / "eval.json"
# data/ sits next to app/ in Docker (/app/data) and at the repo root locally.
_CANDIDATE_DATA_DIRS = [Path(__file__).parents[2] / "data", Path(__file__).parents[3] / "data"]
_DATA_DIR = next((p for p in _CANDIDATE_DATA_DIRS if p.exists()), _CANDIDATE_DATA_DIRS[0])
_PUBLISHED_FILE = _DATA_DIR / "eval" / "eval_report.json"
# In the order they are tried (a list so tests can point it elsewhere).
_REPORT_FILES = [_EVAL_FILE, _PUBLISHED_FILE]


@router.get("/eval")
def get_eval() -> JSONResponse:
    report = next((p for p in _REPORT_FILES if p.exists()), None)
    if report is None:
        raise HTTPException(
            status_code=404,
            detail="Evaluation results not found. Run: python server/scripts/run_eval.py --publish",
        )
    return JSONResponse(content=json.loads(report.read_text(encoding="utf-8")))
