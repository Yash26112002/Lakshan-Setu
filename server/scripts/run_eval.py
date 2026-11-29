#!/usr/bin/env python3
"""Score the real lexicon pipeline on data/eval/*.jsonl and write var/eval.json.

    python server/scripts/run_eval.py

Files (one JSON object per line):
    everyday_{hi,hr,pa}.jsonl ordinary sentences with no symptom: any match is a false symptom
    filler_{hi,hr,pa}.jsonl   complaints wrapped in time and filler words: only the listed symptom,
                              and "highlight" (if given) must be exactly the words marked
    {hi,hr,pa}_speech.jsonl   hand-written first-person sentences
    pa_dataset.jsonl          generated from the Punjabi spreadsheet by import_dataset.py
    hr_dataset.jsonl          generated from the Haryanvi spreadsheet by import_dataset.py
    negatives.jsonl           sentences with no symptom: they must match nothing
    test_sentences.jsonl      the first 30 Haryanvi sentences (any listed code, or one it may mean)

Row fields: sentence, language, expected (concepts that must be found), denied (concepts that
must be found as "denied": the patient said they do not have it).
A false positive is a symptom (not denied) the sentence does not contain.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

# In the repo this file is server/scripts/; in the Docker image it is /app/scripts/.
_HERE = Path(__file__).resolve()
_REPO_ROOT = next(r for r in (_HERE.parents[2], _HERE.parents[1]) if (r / "data" / "eval").exists())
_SERVER_DIR = _REPO_ROOT / "server" if (_REPO_ROOT / "server" / "app").exists() else _REPO_ROOT
if str(_SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(_SERVER_DIR))

from app.pipeline.lexicon import load_concepts, match_phrases  # noqa: E402

EVAL_DIR = _REPO_ROOT / "data" / "eval"
OUTPUT_FILE = _REPO_ROOT / "var" / "eval.json"
# The copy that ships with the app (var/ is never pushed or put in the image). The /eval page uses a fresh
# var/eval.json when there is one, and this file otherwise. Refresh it with:  python server/scripts/run_eval.py --publish
PUBLISHED_FILE = _REPO_ROOT / "data" / "eval" / "eval_report.json"
LANGUAGES = ("hi", "hr", "pa", "mr")


def _read(name: str) -> list[dict]:
    path = EVAL_DIR / name
    if not path.exists():
        return []
    rows = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if line and not line.startswith("#"):
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                print(f"[eval] {name}:{n}: bad JSON ({exc})", file=sys.stderr)
    return rows


def _score(rows: list[dict], language: str) -> dict:
    """Recall over expected items, false positives, and the failing rows."""
    items = found_items = fps = 0
    failing: list[dict] = []
    for r in rows:
        matches = match_phrases(r["sentence"], language)
        present = {m.concept_id for m in matches if not m.negated}
        denied = {m.concept_id for m in matches if m.negated}
        expected, must_deny = set(r.get("expected", [])), set(r.get("denied", []))
        missed = (expected - present) | (must_deny - denied)
        extra = present - expected
        if r.get("highlight") and r["highlight"] not in {m.patient_words for m in matches}:
            missed |= {f"highlight:{r['highlight']}"}
        items += len(expected) + len(must_deny)
        found_items += len(expected) + len(must_deny) - len(missed)
        fps += len(extra)
        if missed or extra:
            failing.append({
                "id": r.get("id"), "sentence": r["sentence"],
                "expected": sorted(expected), "denied": sorted(must_deny),
                "found": sorted(present), "found_denied": sorted(denied),
                "missed": sorted(missed), "extra": sorted(extra),
            })
    return {
        "rows": len(rows),
        "items": items,
        "found": found_items,
        "recall": round(found_items / items, 3) if items else None,
        "false_positives": fps,
        "failing": failing,
    }


def _everyday(rows: list[dict], language: str) -> dict:
    """Sentences with no symptom. Any match at all (even a denied one) is a false symptom."""
    failing = []
    false_symptoms = 0
    for r in rows:
        matches = match_phrases(r["sentence"], language)
        if matches:
            false_symptoms += len(matches)
            failing.append({
                "id": r.get("id"), "sentence": r["sentence"], "expected": [], "denied": [], "found": sorted(m.concept_id for m in matches),
                "found_denied": [], "missed": [], "extra": sorted(m.concept_id for m in matches),
            })
    n = len(rows)
    return {
        "rows": n, "false_symptoms": false_symptoms,
        "false_per_100": round(false_symptoms / n * 100, 1) if n else None,
        "failing": failing,
    }


def _legacy(rows: list[dict]) -> dict:
    """The original 30 Haryanvi sentences, scored against plain machine translation."""
    concepts = load_concepts()
    out_rows = []
    ls_correct = plain_total = 0
    for rec in rows:
        expected = set(rec.get("expected_codes", []))
        matches = [m for m in match_phrases(rec["sentence"], "hr") if not m.negated]
        found = [m.concept_id for m in matches]
        # A concept counts when it, or one of the things it may mean, is expected.
        reach = set(found)
        for m in matches:
            reach |= set(concepts[m.concept_id].may_mean)
        correct = bool(reach & expected)
        ls_correct += correct
        plain_total += bool(rec.get("plain_correct"))
        out_rows.append({
            "id": rec.get("id"), "sentence": rec["sentence"], "expected_codes": sorted(expected),
            "lakshan_setu_found": found, "plain_translation": rec.get("plain_translation", ""),
            "plain_correct": bool(rec.get("plain_correct")), "correct": correct,
        })
    total = len(out_rows)
    return {
        "summary": {
            "total": total,
            "lakshan_setu_correct": ls_correct,
            "lakshan_setu_accuracy": round(ls_correct / total, 3) if total else 0.0,
            "plain_translation_correct": plain_total,
            "plain_translation_accuracy": round(plain_total / total, 3) if total else 0.0,
        },
        "rows": out_rows,
    }


def run_eval(write: bool = True) -> dict:
    negatives = _read("negatives.jsonl")
    languages: dict[str, dict] = {}
    for lang in LANGUAGES:
        neg = _score([r for r in negatives if r.get("language") == lang], lang)
        languages[lang] = {
            "everyday": _everyday(_read(f"everyday_{lang}.jsonl"), lang),
            "filler": _score(_read(f"filler_{lang}.jsonl"), lang),
            "speech": _score(_read(f"{lang}_speech.jsonl"), lang),
            "dataset": _score(_read(f"{lang}_dataset.jsonl"), lang) if (EVAL_DIR / f"{lang}_dataset.jsonl").exists() else None,
            "negatives": neg,
        }
    legacy = _legacy(_read("test_sentences.jsonl"))

    result = {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "languages": languages, **legacy}
    if write:
        OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT_FILE.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Score the lexicon on data/eval and write var/eval.json.")
    parser.add_argument(
        "--publish",
        action="store_true",
        help="also write data/eval/eval_report.json, the copy that is committed and shipped so /eval works on a new deployment",
    )
    args = parser.parse_args()
    result = run_eval()
    for lang, d in result["languages"].items():
        ev, sp, ds, ng = d["everyday"], d["speech"], d["dataset"], d["negatives"]
        ds_txt = f"  dataset recall {ds['recall']:.0%} ({ds['rows']} rows)" if ds and ds["recall"] is not None else ""
        print(
            f"[eval] {lang}: FALSE SYMPTOMS per 100 everyday sentences {ev['false_per_100']} ({ev['rows']} sentences)"
            f"  |  speech recall {sp['recall']:.0%} ({sp['rows']} rows, {sp['false_positives']} false positives)"
            f"{ds_txt}  negatives matched: {ng['false_positives']}/{ng['rows']}  filler ok: {d['filler']['rows'] - len(d['filler']['failing'])}/{d['filler']['rows']}"
        )
    s = result["summary"]
    print(f"[eval] legacy Haryanvi sentences: {s['lakshan_setu_correct']}/{s['total']} (plain translation {s['plain_translation_correct']}/{s['total']})")
    print(f"[eval] Results -> {OUTPUT_FILE}")
    if args.publish:
        PUBLISHED_FILE.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[eval] Published copy -> {PUBLISHED_FILE} (commit it)")


if __name__ == "__main__":
    main()
