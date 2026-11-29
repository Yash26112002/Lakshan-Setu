"""Free-text translation for the consult chat and the doctor's history (Sarvam only).

Supports en-IN <-> hi-IN, pa-IN and mr-IN. Returns None when there is no key,
the pair is not supported, or Sarvam fails, so the app keeps working in
typing-only mode.
"""
from __future__ import annotations

import logging

import httpx

from ..config import get_settings

log = logging.getLogger(__name__)

_SARVAM_URL = "https://api.sarvam.ai/translate"
_SUPPORTED = {"en-IN", "hi-IN", "pa-IN", "mr-IN"}
_client = httpx.AsyncClient(timeout=20.0)


async def translate(text: str, source: str, target: str) -> str | None:
    """Translate between en-IN and hi-IN, pa-IN or mr-IN. Returns None when it cannot."""
    text = text.strip()
    if not text or source == target:
        return text or None
    if source not in _SUPPORTED or target not in _SUPPORTED or "en-IN" not in (source, target):
        return None
    cfg = get_settings()
    if not cfg.sarvam_api_key:
        return None
    try:
        resp = await _client.post(
            _SARVAM_URL,
            headers={"api-subscription-key": cfg.sarvam_api_key},
            json={
                "input": text[:1000],
                "source_language_code": source,
                "target_language_code": target,
                "model": "mayura:v1",
                # Pure Hindi/Punjabi/Marathi/English with no code-mixing: the patient must read
                # and hear their own language, not Hinglish.
                "mode": "formal",
            },
        )
        resp.raise_for_status()
    except httpx.HTTPError as exc:
        log.warning("Sarvam translate failed: %s", exc)
        return None
    return str(resp.json().get("translated_text", "")).strip() or None
