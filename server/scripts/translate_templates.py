#!/usr/bin/env python3
"""Developer tool: ask Sarvam Translate (hi-IN -> pa-IN) for Punjabi candidates.

    SARVAM_API_KEY=... python server/scripts/translate_templates.py [--write]

Covers data/consult/questions.json (text and option labels), data/consult/advice.json and the
prescription phrases in data/rx/rx_templates.json. Without --write it only prints what it would
change. Everything it writes stays "verified": false until a Punjabi reader has checked it.
Phrases with a {n} placeholder are sent with a digit and the digit is put back.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

_ROOT = next(r for r in (Path(__file__).resolve().parents[2], Path(__file__).resolve().parents[1]) if (r / "data" / "consult").exists())
sys.path.insert(0, str(_ROOT / "server" if (_ROOT / "server" / "app").exists() else _ROOT))

from app.providers.translate import translate  # noqa: E402

DATA = _ROOT / "data"


async def to_pa(hi: str) -> str:
    marked = hi.replace("{n}", "7")
    out = await translate(marked, "hi-IN", "pa-IN")
    return out.replace("7", "{n}") if out and "7" in out else (out or "")


async def main(write: bool) -> int:
    if not os.getenv("SARVAM_API_KEY"):
        print("Set SARVAM_API_KEY to run this (developer machine only).")
        return 1

    changes = 0
    qpath, apath, rpath = (DATA / "consult" / "questions.json", DATA / "consult" / "advice.json", DATA / "rx" / "rx_templates.json")
    questions, advice = json.loads(qpath.read_text("utf-8")), json.loads(apath.read_text("utf-8"))
    rx = json.loads(rpath.read_text("utf-8"))

    async def fill(obj: dict, src: str, dst: str) -> None:
        nonlocal changes
        new = await to_pa(obj[src])
        if new and new != obj.get(dst):
            print(f"  {obj[src]}  ->  {new}")
            obj[dst] = new
            obj["verified"] = False
            changes += 1

    for q in questions:
        await fill(q, "hi", "pa")
        for o in q.get("options", []):
            if q.get("kind") != "yes_no":
                await fill(o, "label_hi", "label_pa")
    for a in advice:
        await fill(a, "hi", "pa")
    for section in ("frequency", "timing", "form"):
        for key, hi in rx["hi"][section].items():
            new = await to_pa(hi)
            if new and new != rx["pa"][section].get(key):
                print(f"  {hi}  ->  {new}")
                rx["pa"][section][key] = new
                changes += 1

    print(f"{changes} candidate(s)")
    if write:
        qpath.write_text("[\n" + ",\n".join("  " + json.dumps(q, ensure_ascii=False) for q in questions) + "\n]\n", "utf-8")
        apath.write_text("[\n" + ",\n".join("  " + json.dumps(a, ensure_ascii=False) for a in advice) + "\n]\n", "utf-8")
        rx["verified"]["pa"] = False
        rpath.write_text(json.dumps(rx, ensure_ascii=False, indent=1), "utf-8")
        print("written (all still verified: false)")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    raise SystemExit(asyncio.run(main(ap.parse_args().write)))
