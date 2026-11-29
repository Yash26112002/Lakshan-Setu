#!/usr/bin/env python3
"""Developer check: run every patient phrase on the homepage through the real matcher.

    python server/scripts/check_homepage_examples.py

Reads web/src/content/site.ts, finds each phrase (`said: "..."` next to `language: "xx"`, and
each `xx: "..."` inside a `phrases` map) and prints what the doctor's screen would get.
Compare the output with the "Doctor sees" text on the homepage before publishing.
Changes nothing; not used by the running app.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
SERVER = next(p for p in HERE.parents if (p / "app" / "pipeline").is_dir())
sys.path.insert(0, str(SERVER))

from app.pipeline.extract import extract_details  # noqa: E402
from app.pipeline.intents import detect_intents  # noqa: E402
from app.pipeline.lexicon import match_phrases  # noqa: E402
from app.pipeline.normalise import normalise  # noqa: E402


def find_site() -> Path:
    for root in [SERVER.parent, *SERVER.parents]:
        p = root / "web" / "src" / "content" / "site.ts"
        if p.exists():
            return p
    sys.exit("web/src/content/site.ts not found; run this from the repo, not inside the Docker image")


def phrases(src: str) -> list[tuple[str, str]]:
    codes = set(re.findall(r'\bcode:\s*"(\w+)"', src))
    found: list[tuple[str, str]] = []
    for m in re.finditer(r'said:\s*"([^"]+)"[^{}]*?language:\s*"(\w+)"', src, re.S):
        found.append((m.group(2), m.group(1)))
    for m in re.finditer(r'language:\s*"(\w+)"[^{}]*?said:\s*"([^"]+)"', src, re.S):
        found.append((m.group(1), m.group(2)))
    for block in re.finditer(r"phrases:\s*\{([^}]*)\}", src):
        for m in re.finditer(r'\b(\w+):\s*"([^"]+)"', block.group(1)):
            if m.group(1) in codes:
                found.append((m.group(1), m.group(2)))
    seen, out = set(), []
    for item in found:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def describe(text: str, lang: str) -> str:
    norm = normalise(text, apply_dialect=lang == "hr")
    parts = []
    matches = match_phrases(norm, lang)
    for x in matches:
        d = extract_details(text, x.span, lang)
        bits = [("Denies: " if x.negated else "") + x.label_en]
        bits += [b for b in (d.duration, d.severity) if b]
        line = ", ".join(bits)
        if x.ambiguous and x.may_mean:
            line += f" (may mean: {', '.join(x.may_mean).lower()})"
        parts.append(line)
    if detect_intents(text, has_symptom=any(not m.negated for m in matches)).medicine_request:
        parts.append("[asked for medicine]")
    return "; ".join(parts) or "NO MATCH"


def main() -> None:
    src = find_site().read_text(encoding="utf-8")
    rows = phrases(src)
    misses = 0
    for lang, text in rows:
        result = describe(text, lang)
        misses += result == "NO MATCH"
        print(f"{lang:>3} | {text}\n    -> {result}")
    print(f"\n{len(rows)} phrases, {misses} with no match.")


if __name__ == "__main__":
    main()
