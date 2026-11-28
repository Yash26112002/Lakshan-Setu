"""Step 4: Detect patient intents — medicine request, finish, repeat."""
from __future__ import annotations

from dataclasses import dataclass

from .normalise import normalise

_MEDICINE_PHRASES = (
    "दवा बता",
    "दवाई बता",
    "दवा दे",
    "दवाई दे",
    "गोली दे",
    "गोली बता",
    "इंजेक्शन",
    "कोई ऐसी दवा",
    "दवा लिख",
    "dawa bata",
    "dawai de",
)

_FINISH_PHRASES = (
    "बस",
    "हो गया",
    "इतना ही",
    "खत्म",
    "bas",
    "ho gaya",
)

_REPEAT_PHRASES = (
    "फिर से बोलो",
    "फिर से बोलिए",
    "दोबारा बोलो",
    "दोबारा बोलिए",
    "समझ नहीं आया",
    "samajh nahi aaya",
)


@dataclass(frozen=True)
class IntentResult:
    medicine_request: bool = False
    finish: bool = False
    repeat: bool = False


def detect_intents(text: str) -> IntentResult:
    raw_norm = normalise(text, apply_dialect=False).normalised
    dial_norm = normalise(text, apply_dialect=True).normalised

    def _has_any(phrases: tuple[str, ...]) -> bool:
        for p in phrases:
            if p in raw_norm or p in dial_norm:
                return True
        return False

    return IntentResult(
        medicine_request=_has_any(_MEDICINE_PHRASES),
        finish=_has_any(_FINISH_PHRASES),
        repeat=_has_any(_REPEAT_PHRASES),
    )
