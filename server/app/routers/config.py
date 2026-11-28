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
    phrases_file = _LEXICON_DIR / "phrases.json"
    if not phrases_file.exists():
        return 0
    data = json.loads(phrases_file.read_text(encoding="utf-8"))
    return len(data) if isinstance(data, list) else 0


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(ok=True)


@router.get("/config", response_model=ConfigResponse)
def config() -> ConfigResponse:
    s = get_settings()
    return ConfigResponse(
        mode=s.mode,
        tts=s.tts,
        llm=s.llm_enabled,
        lexicon_size=_lexicon_size(),
        translate=s.translate_enabled,
    )
