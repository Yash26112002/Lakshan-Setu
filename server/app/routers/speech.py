"""Speech endpoints: /api/stt and /api/tts (need SARVAM_API_KEY).

/api/stt takes a WAV file and a `language` (hi|hr|pa|mr|en), and returns the transcript
plus an English gist. The two Sarvam calls run in parallel.
/api/tts takes JSON {text, lang} and returns WAV bytes.
Both return 501 with a plain message when no key is set.
"""
from __future__ import annotations

import asyncio
from typing import Optional

import httpx
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import Response

from ..config import get_settings
from ..languages import SARVAM_CODE, sarvam_code
from ..providers.sarvam import text_to_speech, transcribe, translate_to_english
from ..schemas import STTResponse, TTSRequest

router = APIRouter()

_NO_KEY = "Voice needs a Sarvam key. You can type instead."


@router.post("/stt", response_model=STTResponse)
async def stt(
    file: Optional[UploadFile] = File(default=None),
    language: str = Form(default="hi"),
) -> STTResponse:
    cfg = get_settings()
    if not cfg.voice:
        raise HTTPException(status_code=501, detail=_NO_KEY)
    if language not in SARVAM_CODE:
        raise HTTPException(status_code=422, detail="language must be hi, hr, pa, mr or en")
    if file is None:
        raise HTTPException(status_code=422, detail="Attach an audio file")

    audio_bytes = await file.read()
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
        raise HTTPException(
            status_code=502,
            detail=f"Sarvam STT error {exc.response.status_code}: {exc.response.text[:200]}",
        ) from exc
    except httpx.RequestError as exc:
        raise HTTPException(status_code=502, detail=f"Sarvam STT network error: {exc}") from exc

    return STTResponse(text=text, english_gist=english_gist)


@router.post("/tts")
async def tts(body: Optional[TTSRequest] = None) -> Response:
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
        raise HTTPException(
            status_code=502,
            detail=f"Sarvam TTS error {exc.response.status_code}: {exc.response.text[:200]}",
        ) from exc
    except httpx.RequestError as exc:
        raise HTTPException(status_code=502, detail=f"Sarvam TTS network error: {exc}") from exc

    return Response(content=wav_bytes, media_type="audio/wav")
