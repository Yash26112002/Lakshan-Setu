#!/usr/bin/env python3
"""Real Sarvam calls, to check the request fields still work. Needs SARVAM_API_KEY.

    SARVAM_API_KEY=... python server/scripts/smoke_sarvam.py
    docker compose exec app python scripts/smoke_sarvam.py

Does one text-to-speech call for hi-IN and for pa-IN, and one en-IN -> pa-IN translation.
Prints OK or the exact error. The key is read from the environment and never printed.
"""
from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

_HERE = Path(__file__).resolve()
_SERVER = next(r for r in (_HERE.parents[1], _HERE.parents[2] / "server") if (r / "app").exists())
sys.path.insert(0, str(_SERVER))

import httpx  # noqa: E402

from app.providers.sarvam import text_to_speech  # noqa: E402
from app.providers.translate import translate  # noqa: E402


def _why(exc: Exception) -> str:
    if isinstance(exc, httpx.HTTPStatusError):
        return f"HTTP {exc.response.status_code}: {exc.response.text[:300]}"
    return f"{type(exc).__name__}: {exc}"


async def main() -> int:
    key = os.getenv("SARVAM_API_KEY", "")
    if not key:
        print("SARVAM_API_KEY is not set.")
        return 2
    failed = 0
    for code, text in (("hi-IN", "नमस्ते, डॉक्टर साहब आपकी बात पढ़ रहे हैं।"), ("pa-IN", "ਸਤ ਸ੍ਰੀ ਅਕਾਲ, ਡਾਕਟਰ ਸਾਹਿਬ ਤੁਹਾਡੀ ਗੱਲ ਪੜ੍ਹ ਰਹੇ ਹਨ।")):
        try:
            audio = await text_to_speech(text, api_key=key, language_code=code)
            ok = audio[:4] == b"RIFF"
            print(f"text-to-speech {code}: {'OK' if ok else 'FAILED (not a WAV)'} ({len(audio)} bytes)")
            failed += not ok
        except Exception as exc:  # noqa: BLE001
            print(f"text-to-speech {code}: FAILED {_why(exc)}")
            failed += 1
    out = await translate("Do you have fever?", "en-IN", "pa-IN")   # returns None on any failure
    print(f"translate en-IN -> pa-IN: {'OK' if out else 'FAILED (see server log; no text returned)'}")
    failed += not out
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
