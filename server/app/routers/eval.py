"""GET /api/eval — returns the contents of var/eval.json.

Run server/scripts/run_eval.py first to generate the file.
Returns 404 with a helpful message until the script has been run.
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


@router.get("/eval")
def get_eval() -> JSONResponse:
    if not _EVAL_FILE.exists():
        raise HTTPException(
            status_code=404,
            detail=(
                "Evaluation results not found. "
                "Run: python server/scripts/run_eval.py"
            ),
        )
    data = json.loads(_EVAL_FILE.read_text(encoding="utf-8"))
    return JSONResponse(content=data)
