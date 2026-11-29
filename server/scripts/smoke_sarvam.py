#!/usr/bin/env python3
"""Real Sarvam calls, to check the request fields still work. Needs SARVAM_API_KEY.

    SARVAM_API_KEY=... python server/scripts/smoke_sarvam.py
    docker compose exec app python scripts/smoke_sarvam.py

Does one text-to-speech call for hi-IN, pa-IN and mr-IN, feeds each audio back into speech-to-text
(a round trip in the same language), and translates en-IN -> pa-IN and en-IN -> mr-IN.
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

from app.providers.sarvam import text_to_speech, transcribe  # noqa: E402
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
    phrases = (
        ("hi-IN", "नमस्ते, डॉक्टर साहब आपकी बात पढ़ रहे हैं।"),
        ("pa-IN", "ਸਤ ਸ੍ਰੀ ਅਕਾਲ, ਡਾਕਟਰ ਸਾਹਿਬ ਤੁਹਾਡੀ ਗੱਲ ਪੜ੍ਹ ਰਹੇ ਹਨ।"),
        ("mr-IN", "नमस्कार, डॉक्टर तुमची माहिती वाचत आहेत."),
    )
    for code, text in phrases:
        audio = b""
        try:
            audio = await text_to_speech(text, api_key=key, language_code=code)
            ok = audio[:4] == b"RIFF"
            print(f"text-to-speech {code}: {'OK' if ok else 'FAILED (not a WAV)'} ({len(audio)} bytes)")
            failed += not ok
        except Exception as exc:  # noqa: BLE001
            print(f"text-to-speech {code}: FAILED {_why(exc)}")
            failed += 1
            continue
        try:   # round trip: the audio we just made, read back in the same language
            heard = await transcribe(audio, api_key=key, language_code=code)
            print(f"speech-to-text {code}: {'OK' if heard.strip() else 'FAILED (empty transcript)'} -> {heard.strip()[:60]!r}")
            failed += not heard.strip()
        except Exception as exc:  # noqa: BLE001
            print(f"speech-to-text {code}: FAILED {_why(exc)}")
            failed += 1
    for target in ("pa-IN", "mr-IN"):
        out = await translate("Do you have fever?", "en-IN", target)   # None on any failure
        print(f"translate en-IN -> {target}: {'OK -> ' + out if out else 'FAILED (see server log; no text returned)'}")
        failed += not out
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
