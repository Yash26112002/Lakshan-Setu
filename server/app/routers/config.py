"""GET /api/health  and  GET /api/config"""
from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from ..config import get_settings
from ..schemas import ConfigResponse, HealthResponse

router = APIRouter()

_CANDIDATE_LEXICONS = [
    Path(__file__).parents[2] / "data" / "lexicon",
    Path(__file__).parents[3] / "data" / "lexicon",
]
_LEXICON_DIR = next((p for p in _CANDIDATE_LEXICONS if p.exists()), _CANDIDATE_LEXICONS[0])


def _lexicon_size() -> int:
    """How many symptoms the lexicon knows (concepts, not words)."""
    path = _LEXICON_DIR / "concepts.json"
    if not path.exists():
        return 0
    data = json.loads(path.read_text(encoding="utf-8"))
    return len(data) if isinstance(data, list) else 0


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(ok=True)


@router.get("/config", response_model=ConfigResponse)
def config() -> ConfigResponse:
    s = get_settings()
    return ConfigResponse(voice=s.voice, lexicon_size=_lexicon_size(), translate=s.voice)
