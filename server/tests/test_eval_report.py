"""The accuracy page must work on a fresh deployment, where var/ does not exist."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from run_eval import PUBLISHED_FILE, run_eval  # noqa: E402

from app.routers import eval as eval_router  # noqa: E402
from tests.test_api import client  # noqa: E402,F401  (pytest fixture)


def _write(path: Path, marker: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"generated_at": marker, "languages": {}, "summary": {}, "rows": []}), encoding="utf-8")
    return path


def test_a_fresh_local_run_wins_then_the_shipped_copy_then_a_404(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch  # noqa: F811
) -> None:
    fresh, shipped = tmp_path / "var" / "eval.json", tmp_path / "data" / "eval" / "eval_report.json"
    monkeypatch.setattr(eval_router, "_REPORT_FILES", [fresh, shipped])
    nothing = client.get("/api/eval")
    assert nothing.status_code == 404 and "run_eval.py --publish" in nothing.json()["detail"]

    _write(shipped, "shipped")  # a new deployment: no var/, only the committed copy
    assert client.get("/api/eval").json()["generated_at"] == "shipped"

    _write(fresh, "fresh")  # a developer's own newer run takes precedence
    assert client.get("/api/eval").json()["generated_at"] == "fresh"


def test_the_report_that_ships_with_the_app_exists_and_has_what_the_page_needs() -> None:
    assert PUBLISHED_FILE.exists(), "run: python server/scripts/run_eval.py --publish   (then commit data/eval/eval_report.json)"
    shipped = json.loads(PUBLISHED_FILE.read_text(encoding="utf-8"))
    assert {"languages", "summary", "rows"} <= set(shipped)
    assert set(shipped["languages"]) == {"hi", "hr", "pa", "mr"}


def test_the_shipped_report_matches_what_the_matcher_does_today() -> None:
    """If this fails the word lists changed after the report was published: the page would show old numbers.
    Fix: python server/scripts/run_eval.py --publish, and commit data/eval/eval_report.json."""
    shipped = json.loads(PUBLISHED_FILE.read_text(encoding="utf-8"))
    today = json.loads(json.dumps(run_eval(write=False)))
    shipped.pop("generated_at", None)
    today.pop("generated_at", None)
    assert shipped == today, "the shipped accuracy report is out of date: run_eval.py --publish and commit it"


def test_the_shipped_report_holds_nothing_private() -> None:
    text = PUBLISHED_FILE.read_text(encoding="utf-8")
    for needle in ("/Users/", "/home/", "@", "password", "secret", "api_key"):
        assert needle not in text, needle
