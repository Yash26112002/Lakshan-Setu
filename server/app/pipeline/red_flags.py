"""Step 5: Evaluate red-flag rules against session symptom codes."""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

_CANDIDATE_LEXICONS = [
    Path(__file__).parents[2] / "data" / "lexicon",
    Path(__file__).parents[3] / "data" / "lexicon",
]
_LEXICON_DIR = next((p for p in _CANDIDATE_LEXICONS if p.exists()), _CANDIDATE_LEXICONS[0])


@dataclass(frozen=True)
class RedFlagRule:
    id: str
    all_of: list[str]
    any_of: list[str]
    level: str
    alert_en: str
    alert_hi: str
    verified: bool


@lru_cache(maxsize=1)
def load_red_flags() -> list[RedFlagRule]:
    path = _LEXICON_DIR / "red_flags.json"
    if not path.exists():
        return []
    raw: list[dict[str, Any]] = json.loads(path.read_text(encoding="utf-8"))
    return [
        RedFlagRule(
            id=r["id"],
            all_of=r.get("all_of", []),
            any_of=r.get("any_of", []),
            level=r.get("level", "red"),
            alert_en=r["alert_en"],
            alert_hi=r["alert_hi"],
            verified=bool(r.get("verified", False)),
        )
        for r in raw
    ]


def evaluate_red_flags(
    symptom_codes: set[str],
    already_raised_rule_ids: set[str] | None = None,
) -> list[RedFlagRule]:
    """Return newly triggered red-flag rules not yet raised in this session."""
    raised = already_raised_rule_ids or set()
    triggered: list[RedFlagRule] = []
    for rule in load_red_flags():
        if rule.id in raised:
            continue
        if rule.all_of and not all(code in symptom_codes for code in rule.all_of):
            continue
        if rule.any_of and not any(code in symptom_codes for code in rule.any_of):
            continue
        # Guard against empty rules
        if not rule.all_of and not rule.any_of:
            continue
        triggered.append(rule)
    return triggered
