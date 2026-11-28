#!/usr/bin/env python3
"""
Evaluation script: score data/eval/test_sentences.jsonl against the lexicon pipeline
and write results to var/eval.json.

Usage (from repo root):
    python server/scripts/run_eval.py

The script adds server/ to sys.path so it can import app.pipeline.lexicon without
needing an installed package.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

# ── Path setup ────────────────────────────────────────────────────────────────
_REPO_ROOT = Path(__file__).parents[2]
_SERVER_DIR = _REPO_ROOT / "server"
if str(_SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(_SERVER_DIR))

from app.pipeline.lexicon import match_phrases  # noqa: E402

# ── Paths ─────────────────────────────────────────────────────────────────────
_SENTENCES_FILE = _REPO_ROOT / "data" / "eval" / "test_sentences.jsonl"
_VAR_DIR = _REPO_ROOT / "var"
_OUTPUT_FILE = _VAR_DIR / "eval.json"


def run_eval() -> dict:
    _VAR_DIR.mkdir(parents=True, exist_ok=True)

    if not _SENTENCES_FILE.exists():
        print(f"[eval] Sentences file not found: {_SENTENCES_FILE}", file=sys.stderr)
        sys.exit(1)

    rows: list[dict] = []
    total = 0
    ls_correct = 0
    plain_correct_total = 0

    for line_no, line in enumerate(_SENTENCES_FILE.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError as exc:
            print(f"[eval] Line {line_no}: bad JSON — {exc}", file=sys.stderr)
            continue

        sentence: str = rec.get("sentence", "")
        expected: list[str] = rec.get("expected_codes", [])
        plain_translation: str = rec.get("plain_translation", "")
        plain_correct: bool = bool(rec.get("plain_correct", False))

        # Run the lexicon
        matches = match_phrases(sentence)
        found_codes = [m.symptom_code for m in matches]

        # Mark correct if any found code intersects expected
        correct = bool(set(found_codes) & set(expected))

        total += 1
        if correct:
            ls_correct += 1
        if plain_correct:
            plain_correct_total += 1

        rows.append(
            {
                "id": rec.get("id", f"s{line_no:02d}"),
                "sentence": sentence,
                "expected_codes": expected,
                "lakshan_setu_found": found_codes,
                "plain_translation": plain_translation,
                "plain_correct": plain_correct,
                "correct": correct,
            }
        )

    ls_accuracy = round(ls_correct / total, 3) if total else 0.0
    plain_accuracy = round(plain_correct_total / total, 3) if total else 0.0

    result = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "summary": {
            "total": total,
            "lakshan_setu_correct": ls_correct,
            "lakshan_setu_accuracy": ls_accuracy,
            "plain_translation_correct": plain_correct_total,
            "plain_translation_accuracy": plain_accuracy,
        },
        "rows": rows,
    }

    _OUTPUT_FILE.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"[eval] Done — {ls_correct}/{total} correct ({ls_accuracy * 100:.0f}%) "
        f"vs plain translation {plain_correct_total}/{total} ({plain_accuracy * 100:.0f}%)"
    )
    print(f"[eval] Results → {_OUTPUT_FILE}")
    return result


if __name__ == "__main__":
    run_eval()
