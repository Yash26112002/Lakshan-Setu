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

    # Who may create a doctor account: addresses ("a@b.com") and domains ("example-hospital.org" or "@example-hospital.org"),
    # separated by commas or spaces. Empty: open in development, closed in production.
    doctor_allowed_emails: str = ""

    # Behind a proxy that sets a header holding the visitor's real address (Vercel overwrites x-forwarded-for with the real address, so there it is x-forwarded-for), name it
    # here and the rate limits will count the visitor. ONLY set it when every request really passes through that
    # proxy: anyone who can reach the app directly could otherwise write any address into that header.
    client_ip_header: str = ""

    # Hosting knobs. Defaults suit one long-running container. On a serverless host (Vercel) every request may
    # start a new instance: keep each instance's database pool tiny (DB_POOL_SIZE=1, DB_MAX_OVERFLOW=0), set the audio
    # cap under the host's request-body limit (Vercel: 4.5 MB, so MAX_AUDIO_MB=4), and run SKIP_DB_INIT=1 with
    # scripts/init_db.py once per deploy instead of setting the database up on every cold start.
    max_audio_mb: int = 5
    db_pool_size: int = 3
    db_max_overflow: int = 2
    skip_db_init: bool = False

    # New patient visits one IP address may start per hour. Generous on purpose: all of a clinic's kiosks usually
    # share one address, and a busy OPD starts a visit every minute or two.
    max_new_visits_per_hour: int = 120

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
    def doctor_allowlist(self) -> list[str]:
        return [p.strip().lower() for p in self.doctor_allowed_emails.replace(",", " ").split() if p.strip()]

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


def _int_env(name: str, default: int, minimum: int = 1) -> int:
    try:
        return max(minimum, int(os.getenv(name, "") or default))
    except ValueError:
        return default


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
        doctor_allowed_emails=os.getenv("DOCTOR_ALLOWED_EMAILS", ""),
        max_new_visits_per_hour=_int_env("MAX_NEW_VISITS_PER_HOUR", 120),
        client_ip_header=os.getenv("CLIENT_IP_HEADER", "").strip().lower(),
        max_audio_mb=_int_env("MAX_AUDIO_MB", 5),
        db_pool_size=_int_env("DB_POOL_SIZE", 3),
        db_max_overflow=_int_env("DB_MAX_OVERFLOW", 2, minimum=0),
        skip_db_init=os.getenv("SKIP_DB_INIT", "").strip().lower() in {"1", "true", "yes", "on"},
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
    if s.is_production and s.demo_doctor:
        # The demo account's password is shown to every visitor, and a doctor can read every patient.
        raise RuntimeError("APP_ENV=production needs DEMO_DOCTOR=0: the demo doctor is a public login to all patient data.")
    if s.is_production and not s.doctor_allowlist:
        log.warning("DOCTOR_ALLOWED_EMAILS is empty in production: nobody can create a doctor account.")


def doctor_signup_allowed(email: str) -> bool:
    """May this address create a doctor account? Exact addresses and whole domains from DOCTOR_ALLOWED_EMAILS.
    With no list, sign-up is open in development and closed in production."""
    s = get_settings()
    allow = s.doctor_allowlist
    if not allow:
        return not s.is_production
    email = email.strip().lower()
    domain = email.rpartition("@")[2]
    for entry in allow:
        if "@" in entry.lstrip("@"):  # a full address
            if email == entry:
                return True
        elif domain == entry.lstrip("@"):  # a whole domain: exact match, so evilexample-hospital.org does not pass
            return True
    return False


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
