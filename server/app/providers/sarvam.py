"""Sarvam AI: speech-to-text and text-to-speech API calls.

All functions are async and use httpx. They raise httpx.HTTPStatusError on
non-2xx responses so callers can wrap them in a single try/except.
Request fields follow https://docs.sarvam.ai (both endpoints take `language_code`).
"""
from __future__ import annotations

import base64

import httpx

_STT_URL = "https://api.sarvam.ai/speech-to-text"
_TTS_URL = "https://api.sarvam.ai/text-to-speech"

# Shared async client — reuse connections across requests.
_client = httpx.AsyncClient(timeout=30.0)


async def transcribe(
    audio_bytes: bytes,
    filename: str = "audio.wav",
    *,
    api_key: str,
    model: str = "saaras:v4",
    language_code: str = "hi-IN",
) -> str:
    """Transcribe audio in the given language and return the transcript string."""
    resp = await _client.post(
        _STT_URL,
        headers={"api-subscription-key": api_key},
        files={"file": (filename, audio_bytes, "audio/wav")},
        data={"model": model, "mode": "transcribe", "language_code": language_code},
    )
    resp.raise_for_status()
    return str(resp.json().get("transcript", ""))


async def translate_to_english(
    audio_bytes: bytes,
    filename: str = "audio.wav",
    *,
    api_key: str,
    model: str = "saaras:v4",
    language_code: str = "hi-IN",
) -> str:
    """Translate audio to English and return the translation string."""
    resp = await _client.post(
        _STT_URL,
        headers={"api-subscription-key": api_key},
        files={"file": (filename, audio_bytes, "audio/wav")},
        data={"model": model, "mode": "translate", "language_code": language_code},
    )
    resp.raise_for_status()
    return str(resp.json().get("transcript", ""))


async def text_to_speech(
    text: str,
    *,
    api_key: str,
    model: str = "bulbul:v3",
    speaker: str = "shubh",
    language_code: str = "hi-IN",
    sample_rate: int = 22050,
) -> bytes:
    """Convert text to speech and return raw WAV bytes (decoded from base64)."""
    resp = await _client.post(
        _TTS_URL,
        headers={
            "api-subscription-key": api_key,
            "Content-Type": "application/json",
        },
        json={
            "text": text,
            "language_code": language_code,
            "model": model,
            "speaker": speaker,
            "output_audio_codec": "wav",
            "speech_sample_rate": sample_rate,
        },
    )
    resp.raise_for_status()
    audio_b64: str = resp.json()["audios"][0]
    return base64.b64decode(audio_b64)
