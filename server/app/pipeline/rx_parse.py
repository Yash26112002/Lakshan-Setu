"""
Parse an English prescription dictation into structured RxItem rows.

Handles patterns like:
  "Paracetamol 500 one tablet three times a day after food for 3 days"
  "Tab Amoxicillin 250 BD for 5 days"
  "Syrup Paracetamol 125/5ml, 2 teaspoon TDS after food"
  "Metoprolol 25mg OD at night"
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# ── Known medicine names (common OPD medicines in India) ──────────────────────
_KNOWN: list[str] = [
    "paracetamol", "acetaminophen", "ibuprofen", "aspirin",
    "amoxicillin", "amoxycillin", "ampicillin", "azithromycin", "clarithromycin",
    "cetirizine", "chlorpheniramine", "loratadine", "fexofenadine", "levocetirizine",
    "metformin", "glimepiride", "glipizide", "gliclazide",
    "amlodipine", "atenolol", "lisinopril", "losartan", "enalapril", "telmisartan",
    "metoprolol", "carvedilol", "bisoprolol",
    "omeprazole", "pantoprazole", "rabeprazole", "esomeprazole",
    "ranitidine", "domperidone", "ondansetron", "metoclopramide", "dicyclomine",
    "metronidazole", "tinidazole", "fluconazole", "itraconazole",
    "doxycycline", "ciprofloxacin", "ofloxacin", "norfloxacin", "levofloxacin",
    "cefixime", "cefuroxime", "cephalexin", "cefpodoxime", "ceftriaxone",
    "cotrimoxazole", "trimethoprim", "nitrofurantoin",
    "prednisolone", "dexamethasone", "hydrocortisone", "methylprednisolone",
    "salbutamol", "levosalbutamol", "montelukast", "budesonide", "beclomethasone",
    "diclofenac", "aceclofenac", "naproxen", "mefenamic acid", "etoricoxib",
    "tramadol", "codeine", "morphine",
    "calcium", "vitamin d", "vitamin b12", "vitamin c", "iron", "ferrous sulphate",
    "folic acid", "multivitamin", "zinc", "magnesium",
    "clonazepam", "alprazolam", "diazepam", "lorazepam",
    "atorvastatin", "rosuvastatin", "simvastatin",
    "levothyroxine", "thyronorm", "neomercazole",
    "albendazole", "mebendazole",
    "loperamide",
    "nifedipine", "nitroglycerin", "isosorbide",
    "warfarin", "clopidogrel", "enoxaparin",
    "furosemide", "hydrochlorothiazide", "spironolactone",
    "phenobarbitone", "phenytoin", "levetiracetam", "carbamazepine",
    "amitriptyline", "sertraline", "fluoxetine", "escitalopram",
]

_MED_PATTERN = re.compile(
    r"\b(?:" + "|".join(re.escape(m) for m in _KNOWN) + r")\b",
    re.IGNORECASE,
)

# "Tab Paracetamol", "Cap Amoxicillin", "Inj Ceftriaxone", "Syp Paracetamol"
_MED_PREFIX = re.compile(
    r"\b(?:tab(?:let)?s?|cap(?:sule)?s?|inj(?:ection)?|syp|syrup|drops?)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",
    re.IGNORECASE,
)

# Any capitalised word immediately before a strength like "Metoprolol 25mg"
_CAP_BEFORE_STRENGTH = re.compile(
    r"\b([A-Z][a-z]{2,}(?:\s+[A-Z][a-z]+)?)\s+\d+\s*(?:mg|ml|mcg|g|iu)\b"
)

# ── Strength ──────────────────────────────────────────────────────────────────
_STRENGTH = re.compile(
    r"\b(\d+(?:[./]\d+)?)\s*(mg|ml|mcg|g|iu|units?)\b", re.IGNORECASE
)

# ── Dose count ────────────────────────────────────────────────────────────────
_COUNT_WORDS: dict[str, str] = {
    "one": "1", "two": "2", "three": "3", "four": "4", "half": "half"
}
_COUNT = re.compile(
    r"\b(one|two|three|four|half|\d+(?:\.\d+)?)\s+"
    r"(?:tab(?:let)?s?|cap(?:sule)?s?|ml|tsp|teaspoons?|tablespoons?)",
    re.IGNORECASE,
)

# ── Dose form ─────────────────────────────────────────────────────────────────
_FORM_PATTERNS: list[tuple[str, str]] = [
    (r"\btab(?:let)?s?\b", "tablet"),
    (r"\bcap(?:sule)?s?\b", "capsule"),
    (r"\bsyp\b|\bsyrup\b", "syrup"),
    (r"\bdrops?\b", "drops"),
    (r"\binj(?:ection)?\b", "injection"),
    (r"\bcream\b", "cream"),
    (r"\boint(?:ment)?\b", "ointment"),
]
_FORM_RE = re.compile(
    r"\b(" + "|".join(p for p, _ in _FORM_PATTERNS) + r")\b", re.IGNORECASE
)

# ── Frequency ─────────────────────────────────────────────────────────────────
_FREQ_MAP: list[tuple[str, str]] = [
    (r"\bqid\b|\b4\s*times?\s*(a\s*day|daily)\b|\bfour\s+times", "qid"),
    (r"\btds\b|\bthree\s+times?\s*(a\s*day|daily)?\b|\b3\s*times?\s*(a\s*day|daily)?\b", "tds"),
    (r"\bbd\b|\btwice\s*(a\s*day|daily)?\b|\b2\s*times?\s*(a\s*day|daily)?\b", "bd"),
    (r"\bod\b|\bonce\s*(a\s*day|daily)?\b|\b1\s*times?\s*(a\s*day|daily)?\b", "od"),
    (r"\bat\s+night\b|\bnightly\b|\bhs\b|\bbedtime\b", "at_night"),
    (r"\bmorning\s+and\s+(evening|night)\b|\bam\s+and\s+pm\b|\bmorning\s+evening\b", "morning_evening"),
    (r"\bevery\s+morning\b|\bmorning\s+only\b", "morning"),
]

# ── Timing ────────────────────────────────────────────────────────────────────
_TIMING_MAP: list[tuple[str, str]] = [
    (r"\bafter\s+(?:food|meal|meals?|eating)\b|\bpc\b", "after_food"),
    (r"\bbefore\s+(?:food|meal|meals?|eating)\b|\bac\b", "before_food"),
    (r"\bwith\s+(?:food|meal|meals?|eating)\b", "with_food"),
    (r"\bempty\s+stomach\b|\bon\s+empty\b", "empty_stomach"),
]

# ── Duration ──────────────────────────────────────────────────────────────────
_DURATION = re.compile(
    r"\bfor\s+(\d+)\s+(day|days|week|weeks|month|months)\b", re.IGNORECASE
)


@dataclass
class RxItem:
    medicine: str
    strength: str = ""
    dose_count: str = "1"
    form: str = "tablet"
    frequency: str = ""
    timing: str = ""
    duration_days: int | None = None
    duration_weeks: int | None = None
    parse_error: bool = False
    original_line: str = ""


def parse_dictation(dictation: str) -> list[RxItem]:
    """Split dictation on sentence boundaries and parse each into an RxItem."""
    sentences = re.split(r"[.;\n]+", dictation)
    return [item for raw in sentences if (item := _parse_line(raw.strip())) is not None]


def _parse_line(line: str) -> RxItem | None:
    if not line:
        return None
    item = RxItem(medicine="", original_line=line)

    # Medicine name: known list first, then prefix pattern, then cap-before-strength
    m = _MED_PATTERN.search(line)
    if m:
        item.medicine = m.group(0).capitalize()
    else:
        pm = _MED_PREFIX.search(line)
        if pm:
            item.medicine = pm.group(1).strip()
        else:
            cm = _CAP_BEFORE_STRENGTH.search(line)
            if cm:
                item.medicine = cm.group(1).strip()

    if not item.medicine:
        item.parse_error = True
        item.medicine = line[:60]
        return item

    # Strength
    sm = _STRENGTH.search(line)
    if sm:
        item.strength = f"{sm.group(1)} {sm.group(2).lower()}"

    # Form
    fm = _FORM_RE.search(line)
    if fm:
        raw_form = fm.group(1).lower()
        for pat, canonical in _FORM_PATTERNS:
            if re.match(pat, raw_form, re.IGNORECASE):
                item.form = canonical
                break

    # Dose count
    cm = _COUNT.search(line)
    if cm:
        raw_count = cm.group(1).lower()
        item.dose_count = _COUNT_WORDS.get(raw_count, raw_count)

    # Frequency
    for pat, code in _FREQ_MAP:
        if re.search(pat, line, re.IGNORECASE):
            item.frequency = code
            break

    # Timing
    for pat, code in _TIMING_MAP:
        if re.search(pat, line, re.IGNORECASE):
            item.timing = code
            break

    # Duration
    dm = _DURATION.search(line)
    if dm:
        n = int(dm.group(1))
        unit = dm.group(2).lower()
        if "week" in unit:
            item.duration_weeks = n
        else:
            item.duration_days = n

    return item
