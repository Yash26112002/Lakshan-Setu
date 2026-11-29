#!/usr/bin/env python3
"""Offline tool (developer machine): turn a symptom spreadsheet into lexicon v2 files.

    python server/scripts/import_dataset.py --lang pa            # dry run: review files only
    python server/scripts/import_dataset.py --lang hr --manual-rows 96 --write
    python server/scripts/import_dataset.py --lang mr --write

Reads data/source/<punjabi|haryanvi|marathi>_symptoms_english.xlsx (sheet "Symptoms", two columns:
text in the patient's language, English). The English column is the source of truth.

Writes, under data/source/:
    <lang>_review.csv        one row per spreadsheet row; reviewers fix final_<lang> and tick ok
    <lang>_mt_cache.json     Sarvam Translate candidates for broken rows (pa only, --translate)
    concept_clusters.csv     English label -> language-neutral concept; edit and set reviewed=1

With --write it also writes, never into anything the running app loads:
    data/lexicon/packs/<lang>_candidates.json, data/lexicon/concept_candidates.json
    data/eval/<lang>_dataset.jsonl
A reviewer promotes candidate entries into packs/<lang>.json by hand. Everything imported is "verified": false. Only rows with status=clean or ok=1 are used.
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

_REPO = Path(__file__).parents[2]
sys.path.insert(0, str(_REPO / "server"))

from app.pipeline.normalise import normalise  # noqa: E402

SOURCE = _REPO / "data" / "source"
LEXICON = _REPO / "data" / "lexicon"
EVAL = _REPO / "data" / "eval"

FILES = {
    "pa": "punjabi_symptoms_english.xlsx",
    "hr": "haryanvi_symptoms_english.xlsx",
    "mr": "marathi_symptoms_english.xlsx",
}
DEVANAGARI = re.compile(r"[ऀ-ॿ]")
GURMUKHI = re.compile(r"[਀-੿]")

# ── English side: which body part, which sensation ───────────────────────────

BODY = {
    "chest": r"\bchest|breast|sternum|\bheart",
    "stomach": r"stomach|abdom|belly|tummy|epigastr|\bgut\b",
    "throat": r"throat|swallow|tonsil|hoarse|\bvoice",
    "eye": r"\beyes?\b|eyelid|\bvision|\btears?\b",
    "ear": r"\bears?\b|hearing",
    "nose": r"\bnos(e|al)|sinus",
    "head": r"\bhead|migraine|forehead|temple",
    "back": r"\bback\b|waist|spine|lumbar",
    "skin": r"\bskin|\brash|\bboils?\b|\bwound",
    "mouth": r"\bmouth|tongue|teeth|tooth|\bgums?\b|\blips?\b",
    "limb": r"\blegs?\b|\bfoot|\bfeet|\barms?\b|\bhands?\b|joint|\bknees?\b|shoulder|\blimbs?\b",
    "urine": r"urin|bladder",
    "stool": r"stool|bowel|motion|rectum|\banus|piles",
}
SYSTEM = {"chest": "cardiovascular", "stomach": "gastrointestinal", "throat": "respiratory", "eye": "eye",
          "ear": "ear", "nose": "respiratory", "head": "neurological", "back": "musculoskeletal",
          "skin": "skin", "mouth": "gastrointestinal", "limb": "musculoskeletal", "urine": "urinary",
          "stool": "gastrointestinal"}

# A sensation that is a symptom on its own (no body part needed) -> concept id.
STANDALONE = {
    "nausea": (r"nause|queasy|\bmatli", "nausea"),
    "vomiting": (r"vomit|throwing up", "vomiting"),
    "diarrhoea": (r"diarrh|loose (stool|motion)|watery stool", "diarrhoea"),
    "constipation": (r"constipat|hard stool", "constipation"),
    "cough": (r"\bcough", "cough"),
    "phlegm": (r"phlegm|sputum|mucus", "phlegm"),
    "fever": (r"fever|temperature|chills|\bshiver", "fever"),
    "bloating": (r"bloat", "bloating"),
    "gas": (r"\bgas\b|flatulen|belch|burp", "gas"),
    "acidity": (r"\bacid|reflux|heartburn|indigest", "acidity"),
    "dizziness": (r"dizz|vertigo|giddy|light-?headed", "dizziness"),
    "weakness": (r"fatigue|tired|weak|exhaust|lethargy", "weakness"),
    "appetite": (r"appetite|\bhunger", "loss_of_appetite"),
    "sneezing": (r"sneez", "sneezing"),
    "breathless": (r"breath|wheez|\bsob\b", "breathlessness"),
    "sleep": (r"\bsleep|insomnia", "insomnia"),
    "sweating": (r"sweat|perspir", "sweating"),
    "palpitation": (r"palpitat|heart ?beat|racing heart", "palpitations"),
    "itching": (r"itch", "itching"),
    "headache": (r"headache|migraine", "headache"),
    "cold": (r"common cold|coryza|runny nose|catching a cold", "cold"),
    "body_aches": (r"body ache|body pain|aching all over|whole body (pain|ache)", "body_aches"),
}
WEAK_STANDALONE = {"gas", "acidity", "bloating", "phlegm", "itching", "sweating", "headache"}
SENSATION = {
    "pain": r"\bpain|ache|cramp|\bsore\b|tender|hurt",
    "burning": r"\bburn",
    "pressure": r"pressure|tight|heavy|heaviness|squeez",
    "swelling": r"swell|swollen|inflam|puffy|\bedema",
    "discharge": r"discharge|\bpus\b|ooze|runny|leak",
    "bleeding": r"\bblood|bleed|black stool|tarry",
    "numb": r"numb|tingl",
    "discomfort": r"discomfort|uneasy|unease|difficulty|trouble|problem|sensation of",
    "block": r"block|congest|stuffy|stuffed",
    "change": r"irregular|frequent|change|different|abnormal|not normal|less urine|more urine",
    "blur": r"blur|dim\b|double vision|loss of vision",
}
# (body, sensation) pairs that already have a concept in the app.
ALIASES = {
    ("chest", "pain"): "chest_pain", ("chest", "burning"): "chest_burning",
    ("stomach", "pain"): "abdominal_pain", ("head", "pain"): "headache", ("eye", "pain"): "eye_pain",
    ("ear", "pain"): "ear_pain", ("throat", "pain"): "sore_throat", ("back", "pain"): "back_pain",
    ("limb", "pain"): "joint_pain", ("urine", "burning"): "burning_urination",
    ("urine", "pain"): "burning_urination", ("nose", "block"): "nasal_block", ("eye", "blur"): "blurred_vision",
    ("stool", "change"): "altered_bowel_habit", ("stool", "bleeding"): "blood_in_stool",
    ("urine", "bleeding"): "blood_in_urine", ("nose", "bleeding"): "nosebleed",
    ("urine", "change"): "altered_urine",
}
NEGATION_EN = re.compile(r"^(no|not|without|denies|never)\b|\bno (history|complaint)", re.I)
LABELS = {
    "nasal_block": "Blocked nose", "blurred_vision": "Blurred vision", "altered_bowel_habit": "Change in bowel habit",
    "blood_in_stool": "Blood in stool", "blood_in_urine": "Blood in urine", "nosebleed": "Nosebleed",
    "altered_urine": "Change in urine", "constipation": "Constipation", "phlegm": "Phlegm", "bloating": "Bloating", "gas": "Gas",
    "acidity": "Acidity / reflux", "sneezing": "Sneezing",
}


def classify_english(english: str) -> dict:
    """English label -> {concept, body, sensation, negated}. concept is "" when it cannot tell."""
    e = english.lower()
    negated = bool(NEGATION_EN.search(e.strip()))
    all_standalone = [cid for _k, (rx, cid) in STANDALONE.items() if re.search(rx, e)]
    standalone = all_standalone[0] if all_standalone else ""
    body = next((b for b, rx in BODY.items() if re.search(rx, e)), "")
    sens = next((s for s, rx in SENSATION.items() if re.search(rx, e)), "")
    # "Gas pain in the chest" is a chest pain; cough, nausea and the like name the symptom directly.
    if standalone in WEAK_STANDALONE and body and sens:
        standalone = ""
    # "pain in the chest" is a chest symptom, not a stand-alone one; keep stand-alone words
    # like cough/nausea/fever winning because the patient names them directly.
    if standalone in ("itching", "sweating") and body and not sens:
        concept = f"{body}_itching" if standalone == "itching" else standalone
    elif standalone:
        concept = standalone
    elif body and sens:
        concept = ALIASES.get((body, sens), f"{body}_{sens}")
    else:
        concept = ""
    return {"concept": concept, "body": body, "sensation": sens, "negated": negated,
            "keys": [k for k in (body, sens or None) if k] + all_standalone}


def concept_label(concept: str, body: str, sens: str) -> str:
    if concept in LABELS:
        return LABELS[concept]
    if body and sens:
        word = {"pain": "pain", "burning": "burning", "pressure": "pressure", "swelling": "swelling",
                "discharge": "discharge", "bleeding": "bleeding", "numb": "numbness",
                "discomfort": "discomfort", "block": "blockage", "change": "change", "blur": "blurring"}[sens]
        return f"{body.capitalize()} {word}" if sens != "burning" else f"Burning in the {body}"
    return concept.replace("_", " ").capitalize()


# ── Reading and reviewing ────────────────────────────────────────────────────

def read_rows(lang: str) -> list[dict]:
    import openpyxl

    wb = openpyxl.load_workbook(SOURCE / FILES[lang], read_only=True)
    ws = wb["Symptoms"]
    out = []
    for i, r in enumerate(ws.iter_rows(min_row=2, max_col=2, values_only=True), start=2):
        text, english = (str(r[0] or "").strip(), str(r[1] or "").strip())
        if text and english:
            out.append({"row": i, "text": text, "english": english})
    return out


def row_status(lang: str, text: str) -> str:
    """Punjabi rows with any Devanagari letter are broken (wrong letters cannot be shifted back)."""
    if lang == "pa":
        return "broken" if DEVANAGARI.search(text) else "clean"
    return "clean"


def load_review(lang: str) -> dict[int, dict]:
    path = SOURCE / f"{lang}_review.csv"
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as f:
        return {int(r["row"]): r for r in csv.DictReader(f)}


def write_review(lang: str, rows: list[dict], manual_rows: int, mt: dict[str, str]) -> list[dict]:
    old = load_review(lang)
    cols = ["row", "status", "source", f"original_{lang}", "english", f"machine_{lang}", f"final_{lang}", "ok"]
    out = []
    for n, r in enumerate(rows):
        prev = old.get(r["row"], {})
        status = row_status(lang, r["text"])
        out.append({
            "row": r["row"],
            "status": status,
            "source": "manual" if n < manual_rows else ("ai_draft" if manual_rows else "dataset"),
            f"original_{lang}": r["text"],
            "english": r["english"],
            f"machine_{lang}": prev.get(f"machine_{lang}") or mt.get(r["english"], ""),
            f"final_{lang}": prev.get(f"final_{lang}", ""),
            "ok": prev.get("ok", ""),
        })
    with (SOURCE / f"{lang}_review.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(out)
    return out


def usable_text(lang: str, r: dict) -> str | None:
    """The text that may enter the pack: clean rows as written, others only when a reviewer ticked ok."""
    final = (r.get(f"final_{lang}") or "").strip()
    if r["ok"] == "1" and final:
        return final
    if r["status"] == "clean":
        return final or r[f"original_{lang}"]
    return None


async def machine_translate(lang: str, english: list[str]) -> dict[str, str]:
    """Candidate Punjabi sentences for broken rows (dev only, needs SARVAM_API_KEY, cached)."""
    from app.providers.translate import translate

    cache_path = SOURCE / f"{lang}_mt_cache.json"
    cache: dict[str, str] = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    if not os.getenv("SARVAM_API_KEY"):
        print("[import] SARVAM_API_KEY not set: broken rows get no machine candidate.")
        return cache
    sem = asyncio.Semaphore(5)

    async def one(text: str) -> None:
        async with sem:
            got = await translate(text, "en-IN", "pa-IN")
            if got:
                cache[text] = got

    await asyncio.gather(*(one(t) for t in dict.fromkeys(english) if t not in cache))
    cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
    return cache


# ── Concept clusters ─────────────────────────────────────────────────────────

def legacy_concepts(lang: str) -> dict[str, str]:
    """Hand-written Haryanvi phrases from the old phrases.json already know their concept."""
    path = SOURCE / "legacy_hr_variants.json"
    if lang != "hr" or not path.exists():
        return {}
    return {v: item["concept"] for item in json.loads(path.read_text(encoding="utf-8")) for v in item["variants"]}


def build_clusters(lang: str, review: list[dict]) -> dict[str, dict]:
    """english -> cluster info. Rows a reviewer fixed in concept_clusters.csv keep their edit."""
    path = SOURCE / "concept_clusters.csv"
    existing: dict[str, dict] = {}
    others: list[dict] = []
    if path.exists():
        with path.open(encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                (existing.__setitem__(r["english"], r) if r["lang"] == lang else others.append(r))
    clusters: dict[str, dict] = {}
    for r in review:
        eng = r["english"]
        if eng in clusters:
            clusters[eng]["count"] += 1
            continue
        info = classify_english(eng)
        prev = existing.get(eng)
        if prev and prev.get("reviewed") == "1":
            info["concept"] = prev["concept"]
        clusters[eng] = {**info, "count": 1, "reviewed": prev.get("reviewed", "") if prev else "", "lang": lang}
    cols = ["lang", "english", "concept", "body", "sensation", "negated", "count", "reviewed"]
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in others:
            w.writerow({c: r.get(c, "") for c in cols})
        for eng, c in sorted(clusters.items(), key=lambda kv: (kv[1]["concept"] or "~", kv[0])):
            w.writerow({"lang": lang, "english": eng, **{k: c[k] for k in cols if k not in ("lang", "english")}})
    return clusters


# ── Mining slot words from the patient-language side ─────────────────────────

def tokens_of(lang: str, text: str) -> list[str]:
    return normalise(text, apply_dialect=lang == "hr").tokens


# Position, degree and filler words that happen to sit beside one body part in this dataset.
# Mining must never turn them into a body or sensation word ("ਵਿਚ ਦਰਦ" is not chest pain).
STOP_WORDS = frozenset(
    "ਵਿਚ ਵਿੱਚ ਵਿੱਚੋਂ ਠੀਕ ਪਿੱਛੇ ਹੇਠ ਹੇਠਾਂ ਸੀ ਬਿਲਕੁਲ ਰਿਹਾ ਦੌਰਾਨ ਡੂੰਘਾ ਦਿੱਤਾ ਉਗਲ ਇਸਵਿੱਚ ਸਾਰੇਤੋਂ ਹਿੱਸੇ ਅਗਲੇ ਫੈਲਣ ਸੱਟ ਜੀ ਪਿੱਠ ਗਰਦਨ ਕਸਰਤ ਤੇਜ ਜਿਹੇ ਅਜਿਹਾ ਮਾਤਰਾ ਕਦੇ ਲਾਲ "
    "ਪੀਲਾ ਸੁੱਕੀ ਹੈ ਹਨ ਦੀ ਦੇ ਦਾ ਨੂੰ ਤੋਂ ਨੇ ਕੋਈ ਕੁਝ ਇੱਕ ਬਹੁਤ ਥੋੜ੍ਹਾ ਥੋੜਾ ਵਧ ਵੱਧ ਘੱਟ ਸਮੇਂ ਵੀ ਹੋ".split()
)


def _stopwords(lang: str) -> frozenset[str]:
    """Everyday words of the language (data/lexicon/stopwords): never mined as symptom words."""
    from app.pipeline.lexicon import stopwords

    return stopwords(lang)


def mine_words(lang: str, rows: list[tuple[list[str], list[str]]], min_n: int = 2, min_p: float = 0.8) -> dict[str, list[str]]:
    """keyword -> patient-language words that belong to it.

    rows: (tokens, English keywords). A word is given to the one keyword it points to most
    (ties go to the rarer keyword, so "pressure" words do not end up in the "chest" slot).
    """
    n_tok: Counter[str] = Counter()
    n_key: Counter[str] = Counter()
    n_both: Counter[tuple[str, str]] = Counter()
    for toks, keys in rows:
        for t in set(toks):
            n_tok[t] += 1
            for k in set(keys):
                n_both[(t, k)] += 1
        for k in set(keys):
            n_key[k] += 1
    total = max(len(rows), 1)
    best: dict[str, tuple[float, int, str]] = {}
    for (t, k), n in n_both.items():
        p = n / n_tok[t]
        cand = (p, -n_key[k], k)
        if t not in best or cand > best[t]:
            best[t] = cand
    words: dict[str, list[str]] = defaultdict(list)
    for t, (p, _neg, k) in best.items():
        if len(t) < 2 or n_tok[t] < min_n or p < min_p or n_tok[t] / total > 0.2:
            continue
        if t in STOP_WORDS or t in _stopwords(lang) or (lang in ("pa", "mr") and t.isascii()):
            continue
        if n_both[(t, k)] < min_n:
            continue
        words[k].append(t)
    return {k: sorted(v, key=lambda w: -n_tok[w]) for k, v in words.items()}


def build_entries(lang: str, used: list[tuple[str, dict]], words: dict[str, list[str]]) -> tuple[list[dict], dict[str, dict]]:
    """Pack entries and the new concepts they need."""
    entries: list[dict] = []
    concepts: dict[str, dict] = {}
    seen: set[str] = set()
    for _text, info in used:
        concept = info["concept"]
        if not concept or concept in seen or info.get("legacy"):
            continue
        seen.add(concept)
        if info["body"] and info["sensation"] and not _is_standalone(concept):
            slots = [words.get(info["body"], []), words.get(info["sensation"], [])]
        else:
            slots = [words.get(_key_for(concept, info), [])]
        if not all(slots):
            continue
        entries.append({"concept": concept, "slots": slots, "window": 5 if len(slots) > 1 else 1,
                        "ordered": False, "negatable": True, "verified": False, "source": "dataset"})
        concepts[concept] = {"label": concept_label(concept, info["body"], info["sensation"]),
                             "system": SYSTEM.get(info["body"], "general")}
    return entries, concepts


def _is_standalone(concept: str) -> bool:
    return concept in {cid for _rx, cid in STANDALONE.values()}


def _key_for(concept: str, info: dict) -> str:
    """The English keyword whose mined words stand for a stand-alone concept."""
    return concept if _is_standalone(concept) else (info["keys"][-1] if info["keys"] else concept)


# ── Outputs ──────────────────────────────────────────────────────────────────

def merge_pack(lang: str, entries: list[dict]) -> None:
    """Mined entries go to packs/<lang>_candidates.json. The running app never loads that file:
    a reviewer reads each entry and moves the good ones into packs/<lang>.json by hand."""
    path = LEXICON / "packs" / f"{lang}_candidates.json"
    path.write_text(json.dumps(entries, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def merge_concepts(new: dict[str, dict]) -> int:
    """New concepts go to concept_candidates.json (not loaded), unless they already exist anywhere."""
    loaded = json.loads((LEXICON / "concepts.json").read_text(encoding="utf-8"))
    path = LEXICON / "concept_candidates.json"
    current = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    have = {c["id"] for c in loaded} | {c["id"] for c in current}
    added = 0
    for cid, c in sorted(new.items()):
        if cid not in have:
            current.append({"id": cid, "label_en": c["label"], "system": c["system"], "may_mean": []})
            added += 1
    path.write_text(json.dumps(current, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return added


def write_eval(lang: str, used: list[tuple[str, dict]], row_ids: list[int]) -> None:
    EVAL.mkdir(parents=True, exist_ok=True)
    lines = []
    for (text, info), rid in zip(used, row_ids):
        if not info["concept"]:
            continue
        rec = {"id": f"{lang}-row-{rid}", "language": lang, "sentence": text}
        rec["denied" if info["negated"] else "expected"] = [info["concept"]]
        lines.append(json.dumps(rec, ensure_ascii=False))
    (EVAL / f"{lang}_dataset.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lang", choices=sorted(FILES), required=True)
    ap.add_argument("--manual-rows", type=int, default=0,
                    help="first N rows are hand-written (source=manual); the rest are ai_draft")
    ap.add_argument("--translate", action="store_true", help="ask Sarvam Translate for broken pa rows (needs SARVAM_API_KEY)")
    ap.add_argument("--write", action="store_true", help="write the candidate files and data/eval")
    args = ap.parse_args(argv)
    lang = args.lang

    rows = read_rows(lang)
    mt = asyncio.run(machine_translate(lang, [r["english"] for r in rows if row_status(lang, r["text"]) == "broken"])) if args.translate else {}
    review = write_review(lang, rows, args.manual_rows, mt)
    clusters = build_clusters(lang, review)

    legacy = legacy_concepts(lang)
    used: list[tuple[str, dict]] = []
    row_ids: list[int] = []
    for r in review:
        text = usable_text(lang, r)
        if text:
            info = clusters[r["english"]]
            if text in legacy:
                # Old hand-written phrase: its concept is known, and its words are already in the pack.
                info = {**info, "concept": legacy[text], "negated": False, "keys": [], "legacy": True}
            used.append((text, info))
            row_ids.append(int(r["row"]))

    mining_rows = [(tokens_of(lang, t), c["keys"]) for t, c in used if c["concept"] and not c.get("legacy")]
    words = mine_words(lang, mining_rows)
    entries, new_concepts = build_entries(lang, used, words)

    if args.write:
        added = merge_concepts(new_concepts)
        merge_pack(lang, entries)
        write_eval(lang, used, row_ids)
    else:
        added = 0

    # How many usable rows do the LOADED packs resolve? (candidates are not loaded)
    resolving = None
    if args.write:
        from app.pipeline import lexicon

        lexicon._index.cache_clear()
        lexicon.load_concepts.cache_clear()
        ok = 0
        total = 0
        for (text, info), _ in zip(used, row_ids):
            if not info["concept"]:
                continue
            total += 1
            found = {m.concept_id: m.negated for m in lexicon.match_phrases(text, lang)}
            ok += info["concept"] in found
        resolving = f"{ok}/{total}"

    status = Counter(r["status"] for r in review)
    cluster_concepts = {c["concept"] for c in clusters.values() if c["concept"]}
    print(f"[import] language            {lang}")
    print(f"[import] rows                {len(review)}")
    print(f"[import] clean / broken      {status['clean']} / {status['broken']}")
    print(f"[import] usable rows         {len(used)}")
    print(f"[import] concepts            {len(cluster_concepts)}  ({added} new in concept_candidates.json)")
    print(f"[import] labels w/o concept  {sum(1 for c in clusters.values() if not c['concept'])} of {len(clusters)}")
    print(f"[import] slot entries        {len(entries)}")
    print(f"[import] rows resolved by the loaded pack  {resolving if resolving else 'run with --write to measure'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
