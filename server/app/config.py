"""
Reads environment variables. Sarvam is the only external service the app calls.
"""
from __future__ import annotations

import os
from functools import lru_cache

from pydantic import BaseModel


class Settings(BaseModel):
    sarvam_api_key: str = ""
    sarvam_stt_model: str = "saaras:v4"
    sarvam_tts_model: str = "bulbul:v3"
    sarvam_tts_speaker: str = "shubh"

    database_url: str = "sqlite:///./var/db.sqlite3"

    # A ready-made doctor account so judges can try the doctor side instantly.
    demo_doctor: bool = True

    @property
    def voice(self) -> bool:
        """Speech and translation need a Sarvam key; without one the app is typing-only."""
        return bool(self.sarvam_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings(
        sarvam_api_key=os.getenv("SARVAM_API_KEY", ""),
        sarvam_stt_model=os.getenv("SARVAM_STT_MODEL", "saaras:v4"),
        sarvam_tts_model=os.getenv("SARVAM_TTS_MODEL", "bulbul:v3"),
        sarvam_tts_speaker=os.getenv("SARVAM_TTS_SPEAKER", "shubh"),
        database_url=os.getenv("DATABASE_URL", "sqlite:///./var/db.sqlite3"),
        demo_doctor=os.getenv("DEMO_DOCTOR", "1").strip().lower() not in {"0", "false", "no", "off"},
    )
