# Decisions and assumptions

Smallest sensible assumptions made while building Phase 1 (red flags and follow-ups removed, Sarvam-only voice, three languages). Change any of these if they are wrong.

## Sarvam request fields

- Both Sarvam REST endpoints take **`language_code`**: speech-to-text and text-to-speech (checked against docs.sarvam.ai on 2026-11-28). The brief's table calls the TTS field `target_language_code`; that name is only used by the Translate API (`source_language_code` / `target_language_code`). `server/app/providers/sarvam.py` and `translate.py` use the right name for each.
- Speech-to-text returns the transcript in the spoken language (`mode=transcribe`); the English gist is a second call with `mode=translate` and the same `language_code`. Both run in parallel.
- Translation uses `mayura:v1` in `formal` mode so Hindi and Punjabi come back without English words mixed in.

## Language

- `hr` (Haryanvi) uses `hi-IN` for STT, TTS and translation and the Hindi strings. The Haryanvi pack and dialect swap (Phase 2) apply on top of the Hindi ones for matching.
- Translation is only available between English and Hindi or Punjabi (`en-IN <-> hi-IN`, `en-IN <-> pa-IN`). Hindi to Punjabi is not offered; doctor questions are translated from their English text.
- A doctor question for a Punjabi patient is stored as `text_pa`. A ready-made template uses its `pa` field when it has one (Phase 3); otherwise `text_pa` is translated from the English text. With no key, or if translation fails, the Punjabi patient sees the Hindi text and hears it in the Hindi voice.
- The language picker is the first step of `/patient`. The language is stored on the visit (`Session.language`) and cannot change after the visit starts.
- The Gurmukhi web font is **Noto Sans Gurmukhi** (`@fontsource/noto-sans-gurmukhi`). The brief names `@fontsource/mukta-mahi`, which does not exist on npm.
- `normalise()` now keeps Gurmukhi letters (it used to drop everything outside Devanagari and Latin, which turned Punjabi text into an empty string). Punjabi finish, medicine and repeat phrases were added to `intents.py`, marked `TODO verify`.

## Removed

- Red flags: `red_flags.py`, `red_flags.json`, the `Alert` model, alerts and triage in every API response, the "See first" stamp, the red banner and the amber/green queue colours. `Session.triage` stays in the model as an unused legacy column so old SQLite files still insert; it is never exposed.
- Follow-ups: `followup.py`, the `FollowUp` model, the follow-up route and the `follow_up` status. Old databases keep their `follow_ups` and `alerts` tables, which nothing reads. Any visit with a status the app no longer knows is moved back to `intake` on start-up. `follow_up_days` on the prescription is the doctor's "come back in N days" and stays.
- `phrases.json` lost its `follow_up` and `answer_keywords` fields. A phrase with more than one meaning now shows a "?" on its English label and is stored as `ambiguous`; Phase 2 replaces this with a "May mean: ..." line.
- Browser speech: `browserStt.ts` and the `speechSynthesis` branch of `speak.ts`. The runtime LLM translation path (`_llm` and the `LLM_*` settings).
- The "Not matched in the lexicon" section and its `not_understood` data (already removed from the doctor's screen).
- Patient screens no longer show Yes/No or choice buttons; the patient answers the doctor's questions by voice or by typing. The answer endpoint still accepts a tapped option code.
- "Close without prescription" on the consult screen and `POST /api/doctor/sessions/{id}/seen`. A visit now closes only when the doctor sends a prescription. Visits that older builds closed this way keep the `seen` status and still show as closed.
- The "Yes / No buttons" / "Spoken answer" toggle for the doctor's own questions. It confused more than it helped. The doctor types or speaks a custom question, and the patient answers it by speaking or typing (`kind` is always `free`; a `kind` sent by an old screen is ignored).
- Prescription dictation: the "Dictate or paste" box, its mic, "Fill rows from dictation", `POST /api/sessions/{id}/rx` and `pipeline/rx_parse.py`. The doctor fills the medicine rows by hand. `RxItem` moved to `pipeline/rx_item.py` without `parse_error` / `original_line`; old saved prescriptions that still carry those keys load as before. `Prescription.dictation_en` stays as an unused legacy column so old SQLite files still insert.

## Answering the doctor's questions

- Ready-made Yes/No and choice questions show big option buttons on the patient's screen. The patient can tap one, or still speak or type. The doctor's own questions show only the mic and the text box.
- A tapped answer is stored in the patient's language (Punjabi label for Punjabi patients) with the English label for the doctor.
- A spoken or typed answer is translated once. The same English goes on the question card and on its line in the full transcript, so every transcript line has an English gist, not only the lines from before the doctor's questions.

## Dose pattern

- The doctor picks the times of day for each medicine by tapping morning, afternoon and night, so any combination works (1-0-0, 0-1-0, 1-1-0, …). The buttons read as the usual 1-0-1 pattern. At least one time stays on.
- `frequency` holds the pattern itself (`"1-0-1"`). `rx_explain.py` turns it into the patient's sentence from the `pattern` section of `data/rx/rx_templates.json`: "दिन में दो बार, सुबह और रात को" / "ਦਿਨ ਵਿੱਚ ਦੋ ਵਾਰ, ਸਵੇਰੇ ਅਤੇ ਰਾਤ ਨੂੰ". The patient's screen, the preview and the PDF use the same three slots.
- The old fixed codes (`od`, `bd`, `tds`, `qid`, `at_night`, …) still read as before, so prescriptions saved by older builds are unchanged.
- "4 times a day" (1-1-1-1) is no longer offered. It only ever showed as three slots on the patient's screen and the PDF.

## Times

The server stores and sends every time as UTC. The doctor's screen shows each one as a 24-hour "HH:MM" in its own local time zone (`clockTime` in `web/src/lib/utils.ts`). The transcript used to send a bare "HH:MM" formatted on the server in UTC, so it read 5:30 behind in India. The PDF slip prints IST.

## Queue order

The doctor's queue shows visits being read first, then waiting visits oldest `submitted_at` first, then patients still speaking (oldest first by when they started). Position in the patient's "N patients before you" uses the same order.

## Voice behaviour

- With no key the mic buttons are disabled and "Voice needs a Sarvam key. You can type instead." is shown beside them. This line is written for the people running the kiosk, so it stays in English on every language.
- When Sarvam text-to-speech is unavailable, nothing is spoken and the text stays on screen.
- The doctor dictates in English. In the "ask the patient" panel the dictated text goes into the English box, which is translated for the patient.
- `/api/config` now returns `{ voice, translate, lexicon_size }`. `translate` equals `voice` (both need a Sarvam key).

## Not changed

`docs/plan.md` is the original planning document and still describes red flags, follow-ups and the browser voice. It is kept as history; this file and the README describe the current app.

---

# Phase 2: lexicon v2

## Matching

- A pack item matches when one word from **every** slot sits within `window` tokens (span length, gap words included). Several matches of one entry: the tightest wins. Overlaps between entries: longer span, then higher score. One finding per concept per utterance.
- A word matches at rapidfuzz `ratio` >= 85. If either word is under 5 code points the match must be exact. Synonyms may be several words (e.g. "लूज़ मोशन"); they must appear in a row.
- Negation words are looked for within 2 tokens before or after the span, ignoring words that belong to another match ("भूख नहीं लगती और बुखार है" does not deny the fever). Entries whose phrase already contains the negation ("भूख नहीं लगती") use `negatable: false`.
- A negated match is stored with status `denied` and shown as "Denies: fever". It is left out of the chief complaint, the queue's symptom list and the patient's own screen.
- `may_mean` replaces the old "?" suffix on a label. The doctor sees "May mean: ..." as a muted line. There is no button and no automatic question.
- Normalisation now splits tokens on every punctuation mark, including the danda and hyphens ("कभी-कभी" is two tokens), and drops the Gurmukhi nukta as well as the Devanagari one so "ਬੁਖ਼ਾਰ" and "ਬੁਖਾਰ" are equal.
- The dialect swap (`dialect_hr.json`, renamed from `dialect_normalise.json`) runs only for `hr`, on the patient's text and on the words of every pack loaded for `hr`. No swap entries were added.
- `hr` loads the `hi` pack, then the `hr` pack; modifier files merge the same way.

## Intents

Whole tokens only. "बस" / "bas" / "ਬੱਸ" / "ਬਸ" finish the visit when the word comes last, or when the whole utterance is 4 tokens or fewer. Beyond the brief: in a short utterance the word must not be followed by a postposition ("बस में", "ਬੱਸ ਵਿੱਚ"), and longer finishers ("हो गया", "इतना ही", "खत्म") only count in a short utterance, so "मुझे बुखार हो गया है" is a symptom, not "that's all". Medicine phrases gained the common forms ("दवा बताइए", "दवा दीजिए").

## Data

- The 12 old phrases became concepts and packs. Phrases tagged `haryanvi` went to `packs/hr.json`, `hindi_haryanvi` to `packs/hi.json`. Ones with several meanings became a concept with `may_mean` (`jee_uchatna`, `matha_bhannana`, `jee_ghabrana`); `chakkar_aana` became `dizziness` (may mean vertigo, near-fainting). Every old variant still matches (`server/tests/test_lexicon.py`, using `data/source/legacy_hr_variants.json`). Two now land on a more precise concept ("पेट में दर्द" is `abdominal_pain`, "हाथ पैर सुन्न" is `numbness`); the test allows that.
- `symptoms.json` was merged into `concepts.json` (its `body_system` is `system`). Codes that only existed for red flags and nothing else were dropped.
- New Hindi complaints (all `verified: false`): headache, loss of appetite, cough, cold, vomiting, nausea, loose motions, abdominal pain, weakness, eye / ear / throat pain, burning urination, sleeplessness, back and joint pain, itching, sweating, palpitations, numbness, chest burning.
- Hindi, Punjabi and Haryanvi words and the Punjabi modifier words were written by an AI. None has been read by a native speaker.
- Source spreadsheets moved from `data/sources/` to `data/source/` (the name in the brief) and are excluded from the image by `.dockerignore`.

## Importer

- One tool, `server/scripts/import_dataset.py --lang pa|hr`; `import_pa_dataset.py` is the Punjabi entry point. The brief asks for both names, so the second just calls the first.
- Clustering is **rule-based** (English keywords: body part + sensation, plus stand-alone symptoms). The optional LLM clustering was not built, because it needs a key I do not have and the rule-based result is reviewable in `concept_clusters.csv`. It finds 72 concepts for Punjabi, not 100 to 150; 297 of 1,097 English labels have no concept yet (they stay in the CSV for a reviewer). Hand-edit `concept` and set `reviewed=1`; the next run keeps it.
- Slot words are mined from the patient-language side: each word is given to the English keyword it points to most (at least 2 rows, at least 80% of the time). A stop list removes position and filler words that sat beside one body part ("ਵਿਚ", "ਠੀਕ", "ਪਿੱਛੇ"). These are candidates for a reader to check, not facts.
- Punjabi: 789 of 1,553 rows are clean, 764 broken (any Devanagari letter). Broken rows are **not** used. `--translate` would ask Sarvam Translate for a candidate Punjabi sentence; it was not run, because that sends the dataset to Sarvam with the developer's key.
- Haryanvi: rows 2 to 97 are `source=manual`, the rest `ai_draft`. Rows that came from the old phrases take their concept from the old phrase list. All rows are imported unverified.
- The spreadsheet rows that are only modifiers ("Very severe pain", "Mild pain") have no concept and are skipped.

## Evaluation

- `data/eval/{hi,hr,pa}_speech.jsonl` (27, 28 and 28 sentences) and `negatives.jsonl` (24) were written by an AI. `pa_dataset.jsonl` and `hr_dataset.jsonl` are the spreadsheet rows, so their recall is a regression guard, not a fair test (the words were mined from them).
- The old 30 sentences stay as Haryanvi cases. One expected code list gained `abdominal_pain` next to `abdominal_cramps`, because that concept did not exist when the sentence was written.
- A row passes when every expected concept is found and every `denied` one is found as denied. A false positive is a symptom (not denied) the row does not list; on `negatives.jsonl` any match counts.
- `/eval` shows the three languages side by side above the old table. `server/tests/test_eval.py` fails if recall drops under the thresholds.

## Doctor screen

- Findings show label, the patient's words highlighted, duration, pattern and severity, an "unverified" tag and the "May mean" line. Denied findings are listed under the table as "Denies: ...".
- The English gist under each transcript line is labelled "Machine translation, may be wrong".
- **Not done as written:** the brief says unmatched stretches "stay in the existing 'not understood' block". That block was removed earlier at the product owner's explicit request ("Not matched in the lexicon"), so it is not brought back.

---

# Phase 3: Punjabi end to end

- **Templates:** `data/consult/questions.json` (question `pa`, option `label_pa`), `advice.json` (`pa`) and `data/rx/rx_templates.json` (renamed from `hindi_templates.json`, now `hi` and `pa` sections) carry Punjabi. All of it is marked `"verified": false`. I wrote the Punjabi myself, because generating candidates needs a Sarvam key; `server/scripts/translate_templates.py` (Sarvam Translate, hi-IN to pa-IN, `--write`) regenerates them on a developer machine and keeps them unverified.
- **Prescription text:** the server always builds both languages (`explain_hi` / `explain_pa`, `timing_*`, `duration_*`, `follow_up_*`, `explanation_*`, advice `pa`). The screens pick by the visit's language. A Haryanvi patient gets Hindi. `rx_explain.py` takes `lang`.
- **Custom advice:** translated en to hi always, and en to pa for Punjabi patients. With no key a Punjabi patient sees (and the PDF prints) the doctor's English line, never Hindi in a Gurmukhi font.
- **PDF:** font and shaping follow the visit language (`guru` / `pan` for Punjabi, `deva` / `hin` for Hindi). One Noto Sans Gurmukhi family (it also has Latin letters and digits) draws the whole Punjabi slip. I rendered it and checked the vowel signs and conjuncts by eye. A test checks that the Gurmukhi font has every character of every Punjabi string the slip can print. Text extraction from a shaped PDF is garbled (that is the PDF's text layer, not what is drawn), so the tests do not compare Gurmukhi text.
- **Font source:** `@expo-google-fonts/mukta-mahi` does not exist on npm, and Mukta Mahi is a Gujarati font, not Gurmukhi. The files come from `@expo-google-fonts/noto-sans-gurmukhi` 0.4.1 (SIL OFL, licence text beside them).
- **Voice prompts:** every spoken prompt already existed in `web/src/i18n/hi.ts` and `pa.ts` from Phase 1 (greeting by name, "the doctor is reading", the question header, thanks plus "press the green button"). Doctor questions use `text_pa` and the medicine card, "hear all" and the advice are read with the Punjabi voice.
- **Punjabi answers:** yes/no answers recognise Punjabi words; choice answers compare with the Hindi and the Punjabi label.
- **Demo seed:** three patients, each with three first-person lines, one of them a denial. The Haryanvi and Punjabi lines are AI-written.
- **Known limit:** a body word and its pain word must sit within 6 words, so "ਸਿਰ ਵਿੱਚ ਤਿੰਨ ਦਿਨਾਂ ਤੋਂ ਬਹੁਤ ਦਰਦ ਹੈ" (7 words) is not read as a headache. A wider window made "no stomach burning, but head pain" a stomach pain, so I kept 6.

---

# Fixes after review, Phase A: stop the false symptoms

- **Loaded packs are curated only.** The 62 Punjabi and 28 Haryanvi machine-mined entries moved to `packs/pa_candidates.json` and `packs/hr_candidates.json`; 46 auto-generated concepts moved to `concept_candidates.json`. The runtime never opens `*_candidates.json` (a test checks it, and that every loaded entry is `"source": "manual"`). The importer now writes only to the candidates files.
- **`pa.json` is the Punjabi twin of `hi.json`:** the same 39 entries in the same order, with the same windows. A word is in it if it is standard vocabulary I am certain of, or if it appears in at least 3 clean spreadsheet rows whose English text has the matching keyword. The words kept by the rule were: ਜਕੜਨ (chest pain, 8 rows), ਗੈਸ (4), ਜਕੜਨ (cramps, 8), ਗਲ (26), ਖਰਜ (5). Dropped to candidates: ਸੜਨ and ਐਂਠਣ (0 rows). Most standard words (ਪੀੜ, ਦੁਖਦਾ, ਕਮਰ, ਗੋਡੇ, ਨੀਂਦ ...) are not in the spreadsheet at all, because it is written as clinical fragments. They stay on my say-so, `verified: false`, for a Punjabi reader to check.
- **`hr.json`** holds only the team's own six Haryanvi entries. The dataset-mined ones (including the ones that made "मन्नै" a fever) are in the candidates file. In the old `jee_uchatna` entry I removed "खाना" (a stopword) from the first slot; "खान" and "खाने" still match every old variant.
- **Stopwords** (`data/lexicon/stopwords/{hi,hr,pa}.json`, `hr` loads `hi` first): the brief's lists plus pronouns, auxiliaries, kinship, farm and place words. I left "जी", "ਜੀ", "हाँ", "नहीं", "ना" out, because the team's own phrases use them ("जी उचटना", "ना खान में जी करता"). The loader raises `LexiconError` when a stopword is a lone word in a single-slot entry, or in the first slot of a longer entry (a stopword is fine in a later slot, e.g. साँस × चढ़). It also raises when a lone single-slot word occurs in an `everyday_*.jsonl` sentence. Multi-word synonyms ("दिल घबराना") are phrases and are not checked word by word. This needed one engine fix: a slot's window now counts its longest synonym, so a three-word synonym can match.
- **Concepts:** `limb_pain` and `bone_pain` added; हाथ / पैर / हड्डी left the `body_aches`, `joint_pain` and chest words. "हाथ पैर" (hand and foot together) is still body aches, as the old phrases say. A bare "खुजली" / "ਖੁਜਲੀ" is `itching` only. Concepts kept: those a loaded pack uses, plus the ones `may_mean` points to (`vertigo`, `anxiety`, `low_mood`).
- **Everyday tests:** 67 Hindi, 65 Haryanvi and 65 Punjabi sentences with no symptom (all of the brief's examples included), and 10 filler complaints per language that must give only the listed symptom (and, for "मन्नै सुबह तै ताप सै", the highlight "ताप"). All written by me, not by native speakers. `/eval`, `run_eval.py` and pytest show false symptoms per 100 first; pytest fails above 0. They are 0 today in all three languages.
- **Chief complaint:** the lowest finding id that is not denied, which is the first thing spoken (findings are stored utterance by utterance, left to right). Tests: the Punjabi sentence gives "Headache, since this morning", and a denied first finding is skipped.
- **Cost:** Punjabi lost its mined coverage for phlegm, sneezing, blood in stool, blurred vision, bloating, gas, acidity and the rest until Phase B writes curated entries for them. Dataset recall fell (Punjabi 84% to 44%, Haryanvi 80% to 71%) because it now measures only the curated words. That is expected; the speech sets and filler sets are the honest measures.

---

# Fixes after review, Phase B: matching quality

- **Spelling variants** are folded in `normalise()`, so patient text and pack words (and stopwords, modifiers, intents) meet in the same form: ै = े, ौ = ो (Devanagari matras only, not the independent vowels औ / ऐ), ਣ = ਨ, ਲ਼ = ਲ. The nukta and chandrabindu handling is unchanged. Tests cover each pair.
- **Window:** duration words and numbers, units, severity words and the "since" postpositions (से, तै, ਤੋਂ) are read from `modifiers/<lang>.json` and do not count toward a window. Pattern words ("कभी कभी") still count.
- **Clause breakers** (`clause_breakers` in the modifier files: लेकिन मगर पर और ..., अर ..., ਪਰ ਅਤੇ ਤੇ ਜਾਂ ...) block a match that would have to span one, and a negation word is not looked for across one. Known side effect: Punjabi "ਤੇ" also means "on", so "ਸਿਰ ਤੇ ਦਰਦ" (pain on the head) is not read as a headache. I kept it because the brief lists it; say if you want it dropped.
- **Coverage:** curated entries (all `verified: false`, hand-written) for phlegm, sneezing, blood in stool, blurred vision, ear discharge, gas, bloating, acidity and stomach burning in Hindi and Punjabi; Haryanvi gets them by loading Hindi first, plus its own गोड्डे (knee) and कमर टूट entries. Gas is "stomach + gas" rather than the bare word, because "गैस" alone is also the kitchen stove. A bare "बलगम" / "ਕਫ" is phlegm. Punjabi evidence from the clean spreadsheet rows (at least 3 matching rows): ਕਫ 46, ਖੂਨ 56, ਮਲ 22, ਟੱਟੀ 6, ਗੈਸ 4, ਫੁੱਲਣਾ 4, ਐਸਿਡਿਟੀ 4, ਪਸ 4. Fewer than 3 rows (kept as standard vocabulary I am sure of): ਬਲਗਮ, ਛਿੱਕ, ਧੁੰਦਲਾ, ਵਗਣਾ, ਅਫਾਰਾ.
- **Parity test:** the Hindi and Punjabi packs must have exactly the same concepts, and Haryanvi (Hindi first) the same plus three Haryanvi-only ones (`jee_uchatna`, `matha_bhannana`, `near_fainting`, from the team's own phrases). All entries must be unverified.
- **"That's all":** "बस इतना ही", "बस इतना", "ਬੱਸ ਇੰਨਾ ਹੀ", "ਬੱਸ ਇੰਨਾ" finish the visit up to 6 words when the utterance has no non-denied symptom (`detect_intents(text, has_symptom=...)`; the pipeline now matches symptoms first). A bus ("बस में चक्कर आता है") and "बस इतना ही चक्कर आता है" do not finish.
- **Eval:** unchanged numbers for the honest sets (0 false symptoms on everyday sentences, 100% speech recall); dataset recall rose again because of the new curated words (Punjabi 57%, Haryanvi 77%).

---

# Phase C: verification and tidy-up

- **Text-to-speech field name:** the request sends `language_code` (see `server/app/providers/sarvam.py`). A unit test with a mocked HTTP client asserts the exact JSON. `server/scripts/smoke_sarvam.py` makes the real calls. Run on 2026-11-28 with a real key: text-to-speech `hi-IN` OK, `pa-IN` OK, translation `en-IN` to `pa-IN` OK. The API accepts `language_code`, so no change was needed (`target_language_code` is the Translate API's field, not text-to-speech's).
- The old line saying Punjabi patients get a Hindi prescription was removed; since Phase 3 they get Punjabi text, voice and PDF.

---

# Marathi

Marathi is a live language: patients can pick it, speak and type, answer questions, and get a Marathi prescription screen and PDF. Everything Marathi was written by an AI and is **unverified**; a Marathi reader must check it before real patients use it.

- **Sarvam:** `mr-IN` was checked with real calls (`server/scripts/smoke_sarvam.py` now covers it): text-to-speech OK, speech-to-text OK (a round trip of the audio it just made), translation `en-IN` to `mr-IN` OK. Speech-to-text was only tested on synthetic speech, not on real patients.
- **Dataset:** `data/source/marathi_symptoms_english.xlsx` has 1,946 rows (1,639 distinct English meanings), all in Devanagari and all usable (no broken rows like the Punjabi file). Some rows carry a Latin word in brackets (88 rows, for example "(phlegm)"); they were kept. `import_dataset.py --lang mr --write` produced `mr_review.csv`, the clusters, `packs/mr_candidates.json` (77 mined entries, never loaded) and `data/eval/mr_dataset.jsonl`. The mined words skip every word in `stopwords/mr.json`.
- **Loaded pack:** `packs/mr.json` is the Marathi twin of `hi.json` (same concepts; a test enforces it), written by hand with the inflected forms Marathi needs ("छातीत", "छातीच्या", "डोक्यात", "दुखत", "दुखतंय" ...), plus the one-word compounds Marathi writes (पोटदुखी, डोकेदुखी, पाठदुखी, सांधेदुखी, अंगदुखी). The spreadsheet covers mostly chest, stomach, throat, nose, eye and ear complaints, so only 98 of the 510 single words have 3 or more matching rows; the other forms (all the body-part and pain forms for knee, back, limb, bone and so on) are standard vocabulary kept on my own judgement, `verified: false`.
- **Exact matching:** every Marathi entry has `"exact": true` (new pack option: no fuzzy matching). The first fuzzy run on the everyday sentences found "माझा मुलगा दहावीत शिकतो" ("my son studies in 10th") reading as sneezing, because "शिकतो" is one letter from "शिंकतो". Exact matching gave 0 false symptoms and cost about two points of dataset recall (49% to 47%), so I chose it: a wrong symptom is worse than a missing one. The cost is that an ending nobody listed will be missed.
- **Marathi-specific handling:** Marathi attaches "since" and units to the word, so those forms are listed whole in `modifiers/mr.json` (`relative_attached`, `units`: "सकाळपासून", "तीन दिवसांपासून", "दोन आठवड्यांपासून"); Devanagari digits ("३") read as numbers; "बस मध्ये" is a bus, "बस एवढंच सांगायचं आहे" ends the visit; negation words are नाही / नाहीत / नको and the clause breakers are पण / आणि / परंतु / किंवा.
- **Words and screens:** `i18n/mr.ts` (every patient prompt), `questions.json` / `advice.json` (`mr`, `label_mr`), `rx_templates.json` (`mr` section, sentences end with a full stop, not the danda), the app's own replies in `run.py`, and the PDF (Devanagari fonts with the `mar` shaping language; Mukta draws Marathi, so no new font).
- **Not a Haryanvi-style dialect case:** Marathi has no dialect swap file; its own Sarvam code is used (`mr-IN`).
- **Custom doctor text and advice:** translated `en-IN` to `mr-IN` for Marathi patients; with no key the patient sees the Hindi question, and the PDF prints the doctor's English advice (never Hindi in the wrong place).
- **Homepage:** the `languages` list in `web/src/content/site.ts` has Marathi as `live`, so the hero, chips, compare tiles, blue band, footer and the patient's language picker all show it. One hero example and one phrase per compare row were added.
- **Evaluation:** `mr_speech` (30 sentences), `everyday_mr` (71, with the same everyday examples as the other languages), `filler_mr` (10), 8 more `negatives`, all written by me. Results: 0 false symptoms per 100 everyday sentences, 100% speech recall, dataset recall 47% (a regression guard only).
- **Seed:** `seed_demo.py` now creates a fourth, Marathi patient.

## Close without a prescription, test data, PostgreSQL

- **Close visit.** Visits could only end with a prescription, so a test entry or a patient who left stayed in the queue for ever. `POST /api/doctor/sessions/{id}/close` sets the existing `seen` status (and `closed_at`); the consult screen has a two-tap **Close visit** button. A visit that already has a prescription cannot be closed again (409). A closed-without-prescription visit does not count in "done today". The kiosk already had a screen for `seen` ("the doctor has seen what you said").
- **Test data.** `scripts/clear_test_data.py` clears visits and everything hanging off them (including the `alerts` and `follow_ups` tables older builds left behind) and keeps doctors and their sign-ins. Without `--yes` it only lists. With SQLite it copies the file first. The 13 test visits in the development database were cleared this way (backup `var/db.sqlite3.backup-20261129-144406`, git-ignored).
- **PostgreSQL in Docker.** Compose now runs `postgres:16-alpine` (`db`, volume `pgdata`, healthcheck, not published to the host) and points the app at it. `DATABASE_URL` still defaults to the SQLite file, so `uvicorn` and `pytest` need no database. `postgres://` and `postgresql://` URLs are rewritten to the psycopg 3 driver. The only SQLite-specific code was `connect_args` and a boolean `DEFAULT 1/0` in the small forward-only migration; it now writes `TRUE/FALSE`. The whole test suite passes on both (set `TEST_DATABASE_URL`). Existing SQLite data is not migrated except doctor accounts (`scripts/import_doctors_from_sqlite.py`): everything else in it was test data. The default password `lakshan` is fine because the database is not published; set `POSTGRES_PASSWORD` on a shared server. Not done: backups, migrations beyond adding columns (Alembic), several app workers.

## Doctor sign-up with an emailed code

- **Why.** Anyone could create a doctor account with any email. Now the doctor proves they own the address: `POST /api/auth/doctor/signup/start` (details; nothing is created) emails a 6-digit code, `/signup/verify` checks it and only then creates the account and signs in, `/signup/resend` sends a new one. The old one-step `/signup` answers 410. The demo doctor and sign-in are unchanged. One new table, `email_codes`.
- **What is stored.** An HMAC-SHA256 of `challenge_id:code` (key = `SECRET_KEY`), never the code; the pending profile with a password *hash*, never the password. Rows older than 24 hours are deleted on each start call.
- **Limits.** Code lifetime 10 minutes; 5 wrong guesses per code; 60 s between codes for one challenge and 5 codes per challenge; 5 codes per email per hour (counted in the database, existing-account emails included); 20 start/resend calls per IP per hour (in memory, per process).
- **No account enumeration.** If the email already has an account, `/start` still answers 202 with the same fields, the person gets a "you already have an account, sign in" email with no code, and that challenge can never be verified. The password is hashed in both cases so the two take about the same time.
- **Email.** Python's `smtplib` (STARTTLS on 587 or SSL on 465), run in a thread. With no `SMTP_HOST` and not production, the code is written to the server log as `DEV ONLY - email code for ...`; a code is never logged when SMTP is set or in production. In production without SMTP the three endpoints return 503. `APP_ENV=production` without `SECRET_KEY` refuses to start. Outside production a missing `SECRET_KEY` is made once and saved in `var/secret_key` (git-ignored) so codes survive restarts and work across workers.
- **Behind a reverse proxy.** The IP limit uses `request.client.host`. Behind nginx, Caddy or a cloud load balancer that is the proxy's address, so every user would share one limit of 20 calls an hour. Run uvicorn with `--proxy-headers --forwarded-allow-ips=<proxy ip>` (not `*`) so it uses the real client address.
- **Going live.** Gmail with an app password is fine for testing. For real use send from your own domain through a service such as Brevo, Resend, Amazon SES or Zoho, and add the SPF and DKIM records it gives you, or the code lands in spam. Keep the SMTP values in `.env` only.
- **Password length** is now 8 or more for new accounts. Existing accounts with shorter passwords can still sign in.
- **`/api/config`** gained `email` (SMTP is set up) and `dev_email_log` (codes go to the server log), so the sign-up page can say so only outside production.
- **Not done:** the "reset" purpose is reserved in the table but there is no password-reset flow; the per-IP limit is not shared between several app processes; no CAPTCHA.


## PostgreSQL settings (hosted databases)

- `DATABASE_URL` picks the engine. A `postgresql+psycopg://` URL (or `postgres://` / `postgresql://`, which are rewritten to it) works as written, including `?sslmode=require` for a hosted database; the options after `?` reach the driver untouched. An empty `DATABASE_URL` means the default SQLite file.
- Postgres connections use `pool_pre_ping=True` and `pool_recycle=300`, so a connection the database or its proxy dropped while idle is replaced instead of failing a request.
- The code had no MySQL-specific parts to port (no dialect imports, `ON DUPLICATE KEY`, collations or backtick SQL), so nothing changed there. Docker Compose uses `postgres:16-alpine`, with user, password and database name from `.env`; a MySQL service is kept in the file, commented out, for reference only (not tested, driver not installed).
- The whole test suite passes on SQLite and on a local PostgreSQL 16 container (`TEST_DATABASE_URL`). No remote database was used.

## Supabase as the dev and live database

- **Where the URL lives.** Only in `.env`, read by the container at start (`env_file`, optional). It is not in `docker-compose.yml`, not an `ENV` line, not a build argument and not in the image (checked: no `.env*` file, no `DATABASE_URL` in the image config or history, no credentialed URL anywhere under `/app`). `.dockerignore` and `.gitignore` both exclude `.env` and `.env.*` but keep `.env.example`.
- **Connection rules** (`server/app/db.py`): `postgres://` and `postgresql://` become `postgresql+psycopg://`; a hosted host (not localhost, a private address, `*.internal` or a dotless compose service name) with no `sslmode` gets `sslmode=require`; pool of 3 plus 2 overflow, `pool_pre_ping`, `pool_recycle=300`, `connect_timeout=10`. Port 6543 (the transaction pooler) also turns prepared statements off; the session pooler on 5432 needs nothing extra. Connections per process are at most 5, so workers x 5 in total.
- **Startup.** One line, `Database: postgresql on <host>/<name>`, no user or password. The app then checks `SELECT 1` (five tries, two seconds apart, so a local container that is still starting is fine). If it never answers it logs "Could not connect to the database. Check DATABASE_URL in .env (use the Session pooler string)." and exits; the driver's own message is not logged because it names the host and user.
- **Health.** `/api/health` runs `SELECT 1` and returns `{"ok": true, "database": "ok"}` or `{"ok": false, "database": "error"}`, nothing more.
- **Fallback.** Unchanged: with no `DATABASE_URL` (or an empty one) the app uses the SQLite file in `./var`. The local PostgreSQL service is now behind the `localdb` profile.
- **Tests never touch it.** `tests/conftest.py` sets `DATABASE_URL` to in-memory SQLite (or `TEST_DATABASE_URL`) before the app is imported, whatever `.env` or the shell say, and stops the run if the test URL contains `supabase.co` or `supabase.com`.

## Kiosk asks "download the slip?" out loud

- On the done screen, after the thank-you and the "tap the green button" line, the kiosk asks (in the patient's language) whether they want the slip and opens the microphone. A yes presses the same download button the patient could tap (`<a download>`), and the kiosk says it is downloading. A no says the button is below. Anything else is asked once more ("say yes or no"), then left alone. Tapping the button yourself ends the question.
- Typing works too (the panel has the usual "type instead" box).
- It only runs when voice works (a Sarvam key). On a typing-only server nothing is asked and the button is there as before.
- `web/src/lib/yesNo.ts` decides yes / no / unclear: whole words after folding spelling variants, "no" wins over "yes" ("नहीं चाहिए"), Hindi words are accepted from Punjabi and Marathi speakers, English "yes/ok/sure" from everyone. The Punjabi and Marathi word lists and the five new lines are AI-written and need a native speaker (TODO verify).
- Browsers allow a download started by script from the same site, but Safari can ask for a tap first; the green button is always there.

## Security, phase 1: who can reach patient data

An audit found that anyone could read and change any patient's visit by counting 1, 2, 3 in the address, that anyone could become a doctor (and every doctor sees every patient), that the Supabase tables were open to the public `anon` role, and that sign-in tokens were stored in plain text and never expired. Fixes:

- **A secret for each visit.** `POST /api/sessions` returns `visit_token` once; the database keeps only its SHA-256 (`sessions.visit_token_hash`). The kiosk stores it with the visit and sends it as `X-Visit-Token` on every patient-side call (state, utterances, finish, answers, rx). A wrong, missing or other visit's secret answers `404 Session not found`, the same as a visit that does not exist, so real numbers cannot be told apart. A visit from before this change has no secret and is closed to the patient side (the doctor still sees it); a kiosk with such a visit saved just starts over. Visits seeded by `seed_demo.py` are doctor-side only.
- **The prescription PDF.** A plain link cannot carry a header, so `POST /api/sessions/{id}/prescription-link` (visit secret or doctor sign-in) returns an address signed for that visit and valid for 5 minutes (HMAC with `SECRET_KEY`). `GET .../prescription.pdf` opens only with it: a bad signature is 404, an expired one 410. The kiosk and the doctor's panel ask for a fresh link at every download.
- **Speech costs money.** `/api/stt` and `/api/tts` now need a visit (`X-Visit-Id` + secret) or a doctor sign-in. (Pulled forward from phase 2; the size and rate limits are still to do.)
- **Only approved doctors.** `DOCTOR_ALLOWED_EMAILS` lists addresses and whole domains. Anyone else gets exactly the same sign-up screens, but no email and no code that can ever work (a stranger cannot learn the list, and cannot use us to send mail). An existing doctor off the list still gets the "you already have an account" note, and can still sign in; the list governs creating accounts. It is checked again when the code is entered. Empty list: open in development, closed in production. With `APP_ENV=production` the server refuses to start unless `DEMO_DOCTOR=0` (the demo account's password is public).
- **Sign-in tokens** are stored as SHA-256 and expire after 24 hours; startup deletes expired ones and any plain-text ones from older builds (those doctors sign in once more).

### Database exposure

On PostgreSQL, startup runs `ALTER TABLE ... ENABLE ROW LEVEL SECURITY` on every table and revokes all access from the `anon` and `authenticated` roles (Supabase hands them full access to new tables, through its public data API). With the security on and no policy they can read and write nothing; the app connects as the table owner, which is exempt, so nothing changes for it. It runs on every start, so a table added later is covered. If startup logs "Could not turn on row level security", run once in the Supabase SQL editor, for each table: `ALTER TABLE public.<table> ENABLE ROW LEVEL SECURITY;` and then `REVOKE ALL ON ALL TABLES IN SCHEMA public FROM anon, authenticated;`.

## Security, phase 2: abuse limits and hardening

- **Limits live in the database** (`rate_events`), so they hold across restarts and across several app processes. Keys are short hashes, never addresses or IPs; rows older than a day are deleted. Every limit answers `429` with `retry_after` (and a `Retry-After` header).

  | What | Limit |
  |---|---|
  | Wrong sign-ins | 10 per account **from one address**, 30 per address (any accounts), 50 per account (any addresses), each per 15 minutes. A right password wipes that account's own count. Counted this way so someone else cannot lock a doctor out from the doctor's own address. |
  | New visits | 120 per address per hour (`MAX_NEW_VISITS_PER_HOUR`). Higher than the plan's 30 on purpose: a clinic's kiosks share one address and a busy OPD starts a visit every minute or two. |
  | Speech (Sarvam credits) | per visit: 100 speech-to-text and 200 text-to-speech an hour; per doctor: 300 of each. Counted after sign-in, so a stranger is refused (401) before anything is counted. |
  | Sign-up codes | unchanged: 5 per address per hour, 20 calls per address per hour. |

- **Size caps.** Request bodies: 64 KB (audio upload: 6 MB), refused before they are read, including a body that does not announce its size. Audio: 5 MB, read in pieces. Text: 1,000 characters for what a patient says or answers, 2,500 for text to be spoken, 500 for the doctor's own questions, with caps on the prescription fields and lists.
- **Browser protections** on every answer (including refusals): a Content-Security-Policy (own scripts, styles, fonts, images and connections only; blob: audio; the YouTube no-cookie player as the one outside host), `nosniff`, `X-Frame-Options: SAMEORIGIN` and `frame-ancestors 'self'` (the `/demo` page shows the kiosk and the doctor side by side in frames of this same site, so the site may frame itself but no other site may), `Referrer-Policy: same-origin`, `Permissions-Policy` (microphone for this site only), `Cross-Origin-Opener-Policy`, and HSTS in production. The development API docs get no CSP, because they load code from a CDN. `/docs`, `/redoc` and `/openapi.json` are off in production (`create_app()` reads the setting when it builds the app).
- **Errors.** What Sarvam answers (status, body, host) is logged on the server and never sent to the caller, who gets "The speech service had a problem. Try again, or type instead."
- **Container.** Runs as an ordinary user (uid 10001), not root; has a health check (server and database both answer); drops all extra Linux capabilities and cannot gain privileges. `./var` is owned by that user. On a **Linux host** that bind-mounts `./var`, run `chown -R 10001 var` once; on Docker Desktop it just works.
- **Behind a reverse proxy.** Limits count by `request.client.host`. Set `FORWARDED_ALLOW_IPS` to the proxy's address (never `*`) so they count the visitor, not the proxy; otherwise every visitor shares one allowance.
- **Checked in a browser** (the built image): home page (all 18 images, fonts), the kiosk through a whole visit including the PDF, the doctor screens including Download PDF, `/demo` with both frames, and `/eval` produced no blocked resource and no console error.

## Security, phase 3: proof, and what a second review found

The full account, with the tests that guard each fix, is in `docs/SECURITY_AUDIT.md`. Decisions made here:

- **The visitor's address.** A second review found the rate limits trusted only the connection's address, which behind a proxy or Vercel is the proxy's: every visitor would share one allowance and lock the others out. `CLIENT_IP_HEADER` names a header that carries the real address (Vercel overwrites `x-forwarded-for`, so it cannot be forged there); the first address in it is used if it is a real address, otherwise the connection's. It is **off by default** and must only be set when every request goes through that proxy, because anyone who can reach the app directly could otherwise write any address into the header. Behind your own proxy use `FORWARDED_ALLOW_IPS` instead.
- **Sign-up limit in the database.** The per-address limit on sign-up calls was in process memory and so did nothing across several instances; it now uses the same `rate_events` table as every other limit.
- **Sign-in timing.** An unknown account now costs the same password check as a known one, so response time does not reveal which accounts exist.
- **Hosting settings.** `MAX_AUDIO_MB` (default 5; use 4 under Vercel's 4.5 MB request limit), `DB_POOL_SIZE` and `DB_MAX_OVERFLOW` (3 and 2 by default; 1 and 0 for serverless), and `SKIP_DB_INIT=1` with `python scripts/init_db.py` to set the database up once per deploy instead of at every cold start. Defaults are unchanged for the Docker setup.
- **CI** (`.github/workflows/ci.yml`): tests on SQLite and on PostgreSQL, the package audits, the web build, and image checks (not root, no secrets or env files inside). The commands were run locally; the workflow itself has not run on GitHub yet.
- **Pinned** the `uv` installer in the Dockerfile to a fixed version.

### Still to do
The production deployment itself (see "Before going live" in `docs/SECURITY_AUDIT.md`). Later: per-clinic separation, an audit log, two-factor sign-in.

## The accuracy page on a new deployment

`/api/eval` read only `var/eval.json`. `var/` is git-ignored and kept out of the image on purpose (it holds the SQLite file, the signing key and backups), so a fresh deployment answered 404 and the home page's "See the accuracy report" link led to an error. The report now also ships as `data/eval/eval_report.json` (committed, and inside the image with the rest of `data/`); the page uses a fresh `var/eval.json` when there is one and the shipped copy otherwise. `run_eval.py --publish` refreshes it. A test fails when the shipped copy no longer matches what the matcher produces, so the page cannot quietly show old numbers. The report contains only the evaluation sentences already in `data/eval/` and the scores; a test checks it holds no paths, addresses or secret-like words.

## Nothing reaches the doctor before "send to doctor"

- **First visit.** Each line the patient speaks or types is only previewed (`POST /api/sessions/{id}/utterances/preview`): the kiosk still highlights the symptoms, shows the medicine notice and says "ठीक है, और कुछ?", but nothing is saved and the doctor sees nothing. The kiosk keeps the lines, and the green button sends them all with `POST /api/sessions/{id}/finish` (`{"lines": [{text, source, english_gist}]}`), saved in one transaction together with the visit joining the queue. Spoken lines bring their English from speech-to-text; typed ones are translated when they are sent.
- **Saying "बस"** no longer sends the visit: only the button does.
- **Answering a question.** Tapping Yes / No (or a choice) selects it; speaking or typing fills "your answer" (several pieces add up, and Clear starts again). The two replace each other. The answer goes only when the patient presses **send to doctor**. The kiosk says once per question "जवाब भेजने के लिए हरा बटन दबाइए", for a patient who cannot read the screen.
- **Adding more while waiting** works the same way: the lines wait on the kiosk for the green button.
- If sending fails, everything stays on the kiosk and pressing the button again sends it.
- `POST /api/sessions/{id}/utterances` (save one line now) is kept for older kiosks and the tests; the kiosk no longer calls it.

