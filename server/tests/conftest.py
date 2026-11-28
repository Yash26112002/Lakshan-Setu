"""Every test runs with no Sarvam key unless it sets one itself."""
from __future__ import annotations

import pytest

from app.config import get_settings


@pytest.fixture(autouse=True)
def _no_sarvam_key(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
