"""Patient languages and how each one maps to Sarvam's language codes.

Haryanvi has no Sarvam code, so Haryanvi patients are transcribed, spoken to and
translated as Hindi.
"""
from __future__ import annotations

PATIENT_LANGUAGES = ("hi", "hr", "pa", "mr")
DEFAULT_LANGUAGE = "hi"

# Sarvam language_code for speech-to-text, text-to-speech and translation.
SARVAM_CODE: dict[str, str] = {
    "hi": "hi-IN",
    "hr": "hi-IN",
    "pa": "pa-IN",
    "mr": "mr-IN",
    "en": "en-IN",
}


def sarvam_code(language: str) -> str:
    return SARVAM_CODE.get(language, SARVAM_CODE[DEFAULT_LANGUAGE])


def reply_language(language: str) -> str:
    """The language the app's own sentences are written in: hr uses Hindi, pa Punjabi, mr Marathi."""
    return language if language in ("pa", "mr") else "hi"
