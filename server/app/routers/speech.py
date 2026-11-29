"""Speech endpoints: /api/stt and /api/tts (need SARVAM_API_KEY).

/api/stt takes a WAV file and a `language` (hi|hr|pa|mr|en), and returns the transcript
plus an English gist. The two Sarvam calls run in parallel.
/api/tts takes JSON {text, lang} and returns WAV bytes.
Both return 501 with a plain message when no key is set.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Optional

import httpx
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import Response
from sqlmodel import Session as DbSession

from .. import ratelimit as rl
from ..config import get_settings
from ..db import get_session
from ..languages import SARVAM_CODE, sarvam_code
from ..providers.sarvam import text_to_speech, transcribe, translate_to_english
from ..schemas import STTResponse, TTSRequest
from ..visit_auth import speech_caller

router = APIRouter()
log = logging.getLogger("uvicorn.error")

_NO_KEY = "Voice needs a Sarvam key. You can type instead."
_UPSTREAM = "The speech service had a problem. Try again, or type instead."
def max_audio_bytes() -> int:
    """A spoken answer is a few seconds; this is minutes. MAX_AUDIO_MB (default 5)."""
    return get_settings().max_audio_mb * 1024 * 1024
# Calls per hour for one visit or one doctor. A kiosk speaks a prompt or two per screen and records a few answers.
SPEECH_LIMITS = {"visit": {"stt": 100, "tts": 200}, "doctor": {"stt": 300, "tts": 300}, "anon": {"stt": 120, "tts": 120}}
# Before a visit exists (the Listen button and the name microphone on the details screen) a stranger may make short
# requests only: a name is a few seconds of audio and the greeting is one sentence.
ANON_MAX_TTS_CHARS = 300
ANON_MAX_AUDIO_BYTES = 1536 * 1024


def _within_limit(kind: str):
    """Every call spends Sarvam credits: only a kiosk with a real visit, or a signed-in doctor, may make one,
    and only so many an hour. (Who is checked first, so a stranger gets 401, not a count.)"""

    def check(request: Request, who: str = Depends(speech_caller), db: DbSession = Depends(get_session)) -> str:
        # Strangers share one allowance per address; a visit or a doctor has its own.
        key = rl.hashed("ip", rl.client_ip(request)) if who == "anon" else rl.hashed(who)
        limit = SPEECH_LIMITS[who.split(":")[0]][kind]
        wait = rl.retry_after(db, f"speech-{kind}", key, limit, rl.HOUR)
        if wait is not None:
            raise HTTPException(
                status_code=429, detail="Too many voice requests. Try again later, or type instead.",
                headers={"Retry-After": str(wait)},
            )
        rl.record(db, f"speech-{kind}", key)
        return who

    return check


async def _read_audio(file: UploadFile, limit: int) -> bytes:
    """Read the upload in pieces and stop as soon as it is too big, instead of holding all of it in memory."""
    data = bytearray()
    while chunk := await file.read(1024 * 1024):
        data += chunk
        if len(data) > limit:
            raise HTTPException(status_code=413, detail="That recording is too long. Record a shorter answer.")
    return bytes(data)


@router.post("/stt", response_model=STTResponse)
async def stt(
    file: Optional[UploadFile] = File(default=None),
    language: str = Form(default="hi"),
    who: str = Depends(_within_limit("stt")),
) -> STTResponse:
    cfg = get_settings()
    if not cfg.voice:
        raise HTTPException(status_code=501, detail=_NO_KEY)
    if language not in SARVAM_CODE:
        raise HTTPException(status_code=422, detail="language must be hi, hr, pa, mr or en")
    if file is None:
        raise HTTPException(status_code=422, detail="Attach an audio file")

    audio_bytes = await _read_audio(file, ANON_MAX_AUDIO_BYTES if who == "anon" else max_audio_bytes())
    filename = file.filename or "audio.wav"
    code = sarvam_code(language)

    try:
        transcript_call = transcribe(
            audio_bytes, filename, api_key=cfg.sarvam_api_key, model=cfg.sarvam_stt_model, language_code=code
        )
        if language == "en":
            text = await transcript_call
            return STTResponse(text=text, english_gist=text)
        text, english_gist = await asyncio.gather(
            transcript_call,
            translate_to_english(
                audio_bytes, filename, api_key=cfg.sarvam_api_key, model=cfg.sarvam_stt_model, language_code=code
            ),
        )
    except httpx.HTTPStatusError as exc:
        # What Sarvam said can carry details we should not pass on: log the status, tell the caller nothing more.
        log.warning("Sarvam speech-to-text answered HTTP %s", exc.response.status_code)
        raise HTTPException(status_code=502, detail=_UPSTREAM) from exc
    except httpx.RequestError as exc:
        log.warning("Sarvam speech-to-text could not be reached (%s)", type(exc).__name__)
        raise HTTPException(status_code=502, detail=_UPSTREAM) from exc

    return STTResponse(text=text, english_gist=english_gist)


@router.post("/tts")
async def tts(body: Optional[TTSRequest] = None, who: str = Depends(_within_limit("tts"))) -> Response:
    if who == "anon" and body is not None and len(body.text) > ANON_MAX_TTS_CHARS:  # a stranger: short text only
        raise HTTPException(status_code=401, detail="Start a visit to hear longer text.")
    cfg = get_settings()
    if not cfg.voice:
        raise HTTPException(status_code=501, detail=_NO_KEY)
    if body is None or not body.text.strip():
        raise HTTPException(status_code=422, detail="Send some text to speak")

    try:
        wav_bytes = await text_to_speech(
            body.text,
            api_key=cfg.sarvam_api_key,
            model=cfg.sarvam_tts_model,
            speaker=cfg.sarvam_tts_speaker,
            language_code=sarvam_code(body.lang),
        )
    except httpx.HTTPStatusError as exc:
        log.warning("Sarvam text-to-speech answered HTTP %s", exc.response.status_code)
        raise HTTPException(status_code=502, detail=_UPSTREAM) from exc
    except httpx.RequestError as exc:
        log.warning("Sarvam text-to-speech could not be reached (%s)", type(exc).__name__)
        raise HTTPException(status_code=502, detail=_UPSTREAM) from exc

    return Response(content=wav_bytes, media_type="audio/wav")
