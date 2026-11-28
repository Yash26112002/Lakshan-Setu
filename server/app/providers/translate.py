"""Optional free-text translation for the consult chat.

Order: Sarvam Translate (if SARVAM_API_KEY) -> any OpenAI-compatible LLM
(if LLM_* set) -> None. With no keys the app still works: the doctor picks a
ready-made question (already bilingual) or types / speaks the question in Hindi.
"""
from __future__ import annotations

import logging

import httpx

from ..config import get_settings

log = logging.getLogger(__name__)

_SARVAM_URL = "https://api.sarvam.ai/translate"
_client = httpx.AsyncClient(timeout=20.0)


async def _sarvam(text: str, source: str, target: str, api_key: str) -> str | None:
    resp = await _client.post(
        _SARVAM_URL,
        headers={"api-subscription-key": api_key},
        json={
            "input": text[:1000],
            "source_language_code": source,
            "target_language_code": target,
            "model": "mayura:v1",
            # Pure Hindi/English, no code-mixing — the patient must read and hear
            # their own language, not Hinglish.
            "mode": "formal",
        },
    )
    resp.raise_for_status()
    out = str(resp.json().get("translated_text", "")).strip()
    return out or None


async def _llm(text: str, source: str, target: str) -> str | None:
    cfg = get_settings()
    lang = {"hi-IN": "simple spoken Hindi written only in Devanagari script, using Hindi words only "
                     "with no English words at all, as a village doctor would say it",
            "en-IN": "plain clinical English"}[target]
    resp = await _client.post(
        cfg.llm_base_url.rstrip("/") + "/chat/completions",
        headers={"Authorization": f"Bearer {cfg.llm_api_key}"},
        json={
            "model": cfg.llm_model,
            "temperature": 0,
            "messages": [
                {"role": "system", "content": f"Translate the user's text into {lang}. Reply with the translation only."},
                {"role": "user", "content": text[:1000]},
            ],
        },
    )
    resp.raise_for_status()
    out = resp.json()["choices"][0]["message"]["content"].strip()
    return out or None


async def translate(text: str, source: str, target: str) -> str | None:
    """Translate between en-IN and hi-IN. Returns None when no provider works."""
    text = text.strip()
    if not text:
        return None
    cfg = get_settings()
    if cfg.sarvam_api_key:
        try:
            return await _sarvam(text, source, target, cfg.sarvam_api_key)
        except httpx.HTTPError as exc:
            log.warning("Sarvam translate failed: %s", exc)
    if cfg.llm_enabled:
        try:
            return await _llm(text, source, target)
        except (httpx.HTTPError, KeyError, IndexError) as exc:
            log.warning("LLM translate failed: %s", exc)
    return None
