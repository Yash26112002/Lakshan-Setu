"""Step 4: Detect patient intents — medicine request, finish, repeat.

Phrases are matched as whole tokens, never as pieces of a word, so "बस में चक्कर आता है"
(a bus) is not "that's all".
"""
from __future__ import annotations

from dataclasses import dataclass

from .normalise import normalise

# Written as text, compared token by token after normalisation. Punjabi and Marathi lines: TODO verify.
_MEDICINE_PHRASES = (
    "दवा बता", "दवा बताओ", "दवा बताइए", "दवाई बता", "दवाई बताओ", "दवाई बताइए",
    "दवा दे", "दवा दो", "दवा दीजिए", "दवाई दे", "दवाई दो", "दवाई दीजिए",
    "गोली दे", "गोली दो", "गोली दीजिए", "गोली बता", "गोली बताओ",
    "इंजेक्शन", "कोई ऐसी दवा", "दवा लिख", "दवा लिखो", "दवा लिखिए",
    "dawa bata", "dawai de", "dawa de",
    "ਦਵਾਈ ਦੱਸ", "ਦਵਾਈ ਦੱਸੋ", "ਦਵਾਈ ਦੇ", "ਦਵਾਈ ਦਿਓ", "ਦਵਾਈ ਦੇਵੋ",
    "ਗੋਲੀ ਦੇ", "ਗੋਲੀ ਦਿਓ", "ਗੋਲੀ ਦੱਸ", "ਟੀਕਾ",
    # Marathi
    "औषध सांगा", "औषध द्या", "औषध लिहा", "गोळी द्या", "गोळी सांगा", "गोळ्या द्या", "काहीतरी औषध द्या", "औषध दे",
)

# One-word finishers: a whole token, and the utterance is short or the word comes last.
_FINISH_WORDS = ("बस", "bas", "ਬੱਸ", "ਬਸ", "बस्स", "बास")
# Longer finishers: only when the whole utterance is short ("मुझे बुखार हो गया" is a symptom).
_FINISH_PHRASES = ("हो गया", "इतना ही", "खत्म", "ho gaya", "ਹੋ ਗਿਆ", "ਇੰਨਾ ਹੀ", "ਖਤਮ",
                   "एवढंच", "एवढेच", "इतकंच", "इतकेच", "झालं", "झाले", "संपलं")
# "बस इतना ही बताना है": a longer way to say "that's all", only when no symptom was said.
_FINISH_LONG = ("बस इतना ही", "बस इतना", "bas itna", "ਬੱਸ ਇੰਨਾ ਹੀ", "ਬਸ ਇੰਨਾ ਹੀ", "ਬੱਸ ਇੰਨਾ", "ਬਸ ਇੰਨਾ",
                "बस एवढंच", "बस एवढेच", "बस इतकंच", "एवढंच सांगायचं आहे", "एवढेच सांगायचे आहे", "एवढंच सांगायचंय")
_LONG_UTTERANCE = 6
_SHORT_UTTERANCE = 4
# "बस में", "बस से": the bus, not "that's all".
_POSTPOSITIONS = frozenset(
    ("में", "से", "को", "का", "की", "के", "पर", "ने", "ਵਿੱਚ", "ਵਿਚ", "ਤੋਂ", "ਦਾ", "ਦੀ", "ਦੇ", "ਨੂੰ", "ਉੱਤੇ",
     "मध्ये", "ला", "वर", "साठी", "पासून", "तून", "चा", "ची", "चे")
)

_REPEAT_PHRASES = (
    "फिर से बोलो", "फिर से बोलिए", "दोबारा बोलो", "दोबारा बोलिए",
    "समझ नहीं आया", "samajh nahi aaya",
    "ਫਿਰ ਬੋਲੋ", "ਦੁਬਾਰਾ ਬੋਲੋ", "ਸਮਝ ਨਹੀਂ ਆਇਆ",
    "पुन्हा सांगा", "परत सांगा", "पुन्हा बोला", "समजले नाही", "समजलं नाही", "समजला नाही",
)


def _tokens(phrases: tuple[str, ...]) -> tuple[tuple[str, ...], ...]:
    return tuple(tuple(normalise(p).tokens) for p in phrases)


_MEDICINE = _tokens(_MEDICINE_PHRASES)
_FINISH_P = _tokens(_FINISH_PHRASES)
_REPEAT = _tokens(_REPEAT_PHRASES)
_FINISH_L = _tokens(_FINISH_LONG)
_FINISH_W = frozenset(normalise(w).tokens[0] for w in _FINISH_WORDS)


@dataclass(frozen=True)
class IntentResult:
    medicine_request: bool = False
    finish: bool = False
    repeat: bool = False


def _contains(tokens: list[str], phrase: tuple[str, ...]) -> int:
    """Index where `phrase` occurs as whole consecutive tokens, else -1."""
    n = len(phrase)
    if n == 0:
        return -1
    for i in range(len(tokens) - n + 1):
        if tuple(tokens[i : i + n]) == phrase:
            return i
    return -1


def _has_any(variants: list[list[str]], phrases: tuple[tuple[str, ...], ...]) -> bool:
    return any(_contains(t, p) >= 0 for t in variants for p in phrases)


def _is_finish(tokens: list[str], has_symptom: bool) -> bool:
    n = len(tokens)
    if not has_symptom and n <= _LONG_UTTERANCE and any(_contains(tokens, p) >= 0 for p in _FINISH_L):
        return True
    for i, tok in enumerate(tokens):
        if tok not in _FINISH_W:
            continue
        last = i == n - 1
        if last or (n <= _SHORT_UTTERANCE and tokens[i + 1] not in _POSTPOSITIONS):
            return True
    if n <= _SHORT_UTTERANCE:
        return any(_contains(tokens, p) >= 0 for p in _FINISH_P)
    return False


def detect_intents(text: str, has_symptom: bool = False) -> IntentResult:
    """has_symptom: the lexicon found a symptom in this utterance (so "बस में चक्कर" is not "that's all")."""
    plain = normalise(text, apply_dialect=False).tokens
    dialect = normalise(text, apply_dialect=True).tokens
    variants = [plain] if plain == dialect else [plain, dialect]
    return IntentResult(
        medicine_request=_has_any(variants, _MEDICINE),
        finish=any(_is_finish(v, has_symptom) for v in variants),
        repeat=_has_any(variants, _REPEAT),
    )
