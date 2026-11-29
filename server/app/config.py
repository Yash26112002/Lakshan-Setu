"""
Reads environment variables. Sarvam is the only external service the app calls.
"""
from __future__ import annotations

import logging
import os
import secrets
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel

log = logging.getLogger(__name__)

SECRET_KEY_FILE = Path("var/secret_key")  # relative to the working directory, like the default SQLite file


class Settings(BaseModel):
    sarvam_api_key: str = ""
    sarvam_stt_model: str = "saaras:v4"
    sarvam_tts_model: str = "bulbul:v3"
    sarvam_tts_speaker: str = "shubh"

    database_url: str = "sqlite:///./var/db.sqlite3"

    # A ready-made doctor account so judges can try the doctor side instantly.
    demo_doctor: bool = True

    # "production" turns on the strict rules: SECRET_KEY is required and sign-up needs working email.
    app_env: str = "development"
    secret_key: str = ""

    # Email (sends the sign-up code). Empty smtp_host = email off: codes go to the server log in development.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_security: str = "starttls"  # starttls (port 587) or ssl (port 465)
    smtp_user: str = ""
    smtp_password: str = ""
    email_from: str = "Lakshan Setu <no-reply@localhost>"

    @property
    def is_production(self) -> bool:
        return self.app_env.strip().lower() == "production"

    @property
    def email_enabled(self) -> bool:
        return bool(self.smtp_host.strip())

    @property
    def voice(self) -> bool:
        """Speech and translation need a Sarvam key; without one the app is typing-only."""
        return bool(self.sarvam_api_key)


@lru_cache
def get_settings() -> Settings:
    try:
        smtp_port = int(os.getenv("SMTP_PORT", "587") or "587")
    except ValueError:
        smtp_port = 587
    return Settings(
        sarvam_api_key=os.getenv("SARVAM_API_KEY", ""),
        sarvam_stt_model=os.getenv("SARVAM_STT_MODEL", "saaras:v4"),
        sarvam_tts_model=os.getenv("SARVAM_TTS_MODEL", "bulbul:v3"),
        sarvam_tts_speaker=os.getenv("SARVAM_TTS_SPEAKER", "shubh"),
        # An empty DATABASE_URL (as in .env.example) means "use the default", not "no database".
        database_url=os.getenv("DATABASE_URL", "").strip() or "sqlite:///./var/db.sqlite3",
        demo_doctor=os.getenv("DEMO_DOCTOR", "1").strip().lower() not in {"0", "false", "no", "off"},
        app_env=os.getenv("APP_ENV", "development"),
        secret_key=os.getenv("SECRET_KEY", "").strip(),
        smtp_host=os.getenv("SMTP_HOST", "").strip(),
        smtp_port=smtp_port,
        smtp_security=os.getenv("SMTP_SECURITY", "starttls").strip().lower() or "starttls",
        smtp_user=os.getenv("SMTP_USER", "").strip(),
        smtp_password=os.getenv("SMTP_PASSWORD", ""),
        email_from=os.getenv("EMAIL_FROM", "").strip() or "Lakshan Setu <no-reply@localhost>",
    )


def check_startup_settings() -> None:
    """Refuse to start a production server that cannot keep sign-up codes safe."""
    s = get_settings()
    if s.is_production and not s.secret_key:
        raise RuntimeError(
            "APP_ENV=production needs SECRET_KEY. Make one with: "
            'python -c "import secrets; print(secrets.token_urlsafe(48))"'
        )


def secret_key() -> bytes:
    """The key that signs sign-up codes. From SECRET_KEY; otherwise (development only) a random key made once
    and saved in var/secret_key, so codes survive a restart and work across workers."""
    configured = get_settings().secret_key
    if configured:
        return configured.encode()
    if get_settings().is_production:
        raise RuntimeError("SECRET_KEY is required in production")
    return _dev_key_from_file()


@lru_cache
def _dev_key_from_file() -> bytes:
    path = SECRET_KEY_FILE
    try:
        if path.exists():
            return path.read_text(encoding="utf-8").strip().encode()
        path.parent.mkdir(parents=True, exist_ok=True)
        key = secrets.token_urlsafe(48)
        try:
            # O_EXCL: if two workers start together, one writes the key and the other reads it.
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            return path.read_text(encoding="utf-8").strip().encode()
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(key)
        log.warning("Created %s (development secret key). Set SECRET_KEY in production.", path)
        return key.encode()
    except OSError:
        # Read-only disk: a key for this process only. Codes then do not survive a restart.
        log.warning("Could not save %s; using a key that lasts until restart.", path)
        return secrets.token_urlsafe(48).encode()
