"""Speech endpoints — /api/stt and /api/tts (Sarvam mode only).

Both endpoints return 501 in free mode (no SARVAM_API_KEY).
/api/stt accepts a WAV file (multipart), transcribes it twice (Hindi + English
gist), and returns both strings.
/api/tts accepts JSON {text, lang}, synthesises speech, and streams back WAV bytes.
"""
from __future__ import annotations

import httpx
from typing import Optional

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import Response

from ..config import get_settings
from ..providers.sarvam import text_to_speech, transcribe, translate_to_english
from ..schemas import STTResponse, TTSRequest

router = APIRouter()


@router.post("/stt", response_model=STTResponse)
async def stt(file: Optional[UploadFile] = File(default=None)) -> STTResponse:
    cfg = get_settings()
    if cfg.mode != "sarvam":
        raise HTTPException(status_code=501, detail="STT requires SARVAM_API_KEY")
    if file is None:
        raise HTTPException(status_code=422, detail="Attach an audio file")

    audio_bytes = await file.read()
    filename = file.filename or "audio.wav"

    try:
        hindi_text = await transcribe(
            audio_bytes,
            filename,
            api_key=cfg.sarvam_api_key,
            model=cfg.sarvam_stt_model,
        )
        english_gist = await translate_to_english(
            audio_bytes,
            filename,
            api_key=cfg.sarvam_api_key,
            model=cfg.sarvam_stt_model,
        )
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Sarvam STT error {exc.response.status_code}: {exc.response.text[:200]}",
        ) from exc
    except httpx.RequestError as exc:
        raise HTTPException(status_code=502, detail=f"Sarvam STT network error: {exc}") from exc

    return STTResponse(text=hindi_text, english_gist=english_gist)


@router.post("/tts")
async def tts(body: Optional[TTSRequest] = None) -> Response:
    cfg = get_settings()
    if cfg.mode != "sarvam":
        raise HTTPException(status_code=501, detail="TTS requires SARVAM_API_KEY")
    if body is None or not body.text.strip():
        raise HTTPException(status_code=422, detail="Send some text to speak")

    try:
        wav_bytes = await text_to_speech(
            body.text,
            api_key=cfg.sarvam_api_key,
            model=cfg.sarvam_tts_model,
            speaker=cfg.sarvam_tts_speaker,
            language_code=body.lang,
        )
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Sarvam TTS error {exc.response.status_code}: {exc.response.text[:200]}",
        ) from exc
    except httpx.RequestError as exc:
        raise HTTPException(status_code=502, detail=f"Sarvam TTS network error: {exc}") from exc

    return Response(content=wav_bytes, media_type="audio/wav")
