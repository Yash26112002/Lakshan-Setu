"""
Reads environment variables and decides Free vs Sarvam mode.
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

    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""

    database_url: str = "sqlite:///./var/db.sqlite3"

    # A ready-made doctor account so judges can try the doctor side instantly.
    demo_doctor: bool = True

    @property
    def mode(self) -> str:
        return "sarvam" if self.sarvam_api_key else "free"

    @property
    def tts(self) -> str:
        return "sarvam" if self.sarvam_api_key else "browser"

    @property
    def llm_enabled(self) -> bool:
        return bool(self.llm_base_url and self.llm_api_key and self.llm_model)

    @property
    def translate_enabled(self) -> bool:
        """Free-text English <-> Hindi needs Sarvam or an LLM key."""
        return bool(self.sarvam_api_key) or self.llm_enabled


@lru_cache
def get_settings() -> Settings:
    return Settings(
        sarvam_api_key=os.getenv("SARVAM_API_KEY", ""),
        sarvam_stt_model=os.getenv("SARVAM_STT_MODEL", "saaras:v4"),
        sarvam_tts_model=os.getenv("SARVAM_TTS_MODEL", "bulbul:v3"),
        sarvam_tts_speaker=os.getenv("SARVAM_TTS_SPEAKER", "shubh"),
        llm_base_url=os.getenv("LLM_BASE_URL", ""),
        llm_api_key=os.getenv("LLM_API_KEY", ""),
        llm_model=os.getenv("LLM_MODEL", ""),
        database_url=os.getenv("DATABASE_URL", "sqlite:///./var/db.sqlite3"),
        demo_doctor=os.getenv("DEMO_DOCTOR", "1").strip().lower() not in {"0", "false", "no", "off"},
    )
