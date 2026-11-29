# Lakshan Setu: how the project works, end to end

This document explains the whole project: the problem, what happens from the moment a patient walks up to the kiosk to the moment they download their prescription, and, in particular, **what the datasets do and what they do not do**. It describes the code as it is in the repository today (`main`, after the Marathi spreadsheet was added).

---

## 1. The problem and the idea

Doctors posted to villages often do not speak the patient's language, and a consult is short. Patients do not use textbook words: a Haryanvi patient says *"जी उचटता है"* ("my heart is not in it"), which can mean no appetite, nausea or low mood. A plain translator picks one meaning and the doctor never sees the others.

**Lakshan Setu** (लक्षण सेतु, "symptom bridge") is a voice-first OPD (outpatient) app:

- The **patient** picks a language, says what is wrong in their own words (or types it), and later answers the doctor's questions.
- The **doctor** gets one clear English page: each symptom next to the patient's *exact words*, how long it has lasted, whether the patient *denied* something, and a note when a phrase can mean more than one thing.
- The doctor asks questions, writes the prescription, and the patient **hears every medicine read aloud in their own language** and downloads a one-page PDF slip.

Three rules shape every design decision:

1. **The app never diagnoses or prescribes.** It records, translates and explains. The doctor decides.
2. **A wrong symptom in front of a doctor is worse than a missing one.** When unsure, the matcher stays silent.
3. **The patient's own words are always kept** beside the English term.

Languages live today: **Hindi, Haryanvi, Punjabi and Marathi**.

---

## 2. How the datasets help (the short answer)

There is **no machine learning and no model training** in this project. "Dataset" means *curated word lists and test sentences that a deterministic program uses*. They help in five different ways:

| Data | Where | What it does | Used while the app runs? |
|---|---|---|---|
| **Lexicon** (concepts, packs, modifiers, stopwords, dialect map) | `data/lexicon/` | The vocabulary the matcher uses to turn "सीने में बहुत दर्द है" into *Chest pain, severe*. This is the heart of the product. | **Yes** |
| **Consult and prescription templates** | `data/consult/`, `data/rx/` | Ready-made doctor questions, advice lines and the sentence patterns that turn "1-0-1 after food, 3 days" into Hindi or Punjabi. | **Yes** |
| **Source spreadsheets** | `data/source/*.xlsx` | Raw lists of patient phrases with English translations (Punjabi 1,553 rows, Haryanvi 277 rows, Marathi 1,946 rows). Used by a developer tool to find *candidate* words and to test the matcher. | **No** (not even copied into the Docker image) |
| **Evaluation sets** | `data/eval/*.jsonl` | Test sentences with the expected answer. They score the matcher in four languages and fail the build if quality drops or if an everyday word becomes a symptom. | No (tests and the `/eval` page) |
| **Fonts** | `server/app/assets/fonts/`, `web/` | Mukta and Tiro Devanagari Hindi, Noto Sans Gurmukhi, so Hindi, Marathi and Punjabi render correctly on screen and in the PDF. | Yes |

### 2.1 The lexicon: why a word list instead of an AI model

A language model could guess meanings, but it could also invent a symptom, and nobody could audit it. A word list is the opposite: every symptom the app can show a doctor traces back to a line in a JSON file that a native speaker can read, correct and mark `verified`. It also runs with no internet, no key and no cost, and gives the same answer every time. That is why the whole `server/app/pipeline/` folder makes no network calls.

The lexicon has four layers:

```
data/lexicon/
  concepts.json     47 symptoms, language-neutral:  id, English label, body system, may_mean
  packs/hi.json     50 entries  Hindi words           (each entry = slots of synonyms)
  packs/pa.json     50 entries  Punjabi words         (same concepts as Hindi: a test enforces it)
  packs/mr.json     55 entries  Marathi words         (same concepts as Hindi; exact matching only)
  packs/hr.json      8 entries  Haryanvi-only words   (Haryanvi loads Hindi first, then these)
  modifiers/*.json  negation words, severity, pattern, number and unit words, clause breakers
  stopwords/*.json  everyday words that may never create a symptom
  dialect_hr.json   Haryanvi -> Hindi word swaps (Haryanvi patients only)
```

A pack entry says "this concept is present when one word from **every slot** appears close together":

```json
{"concept": "chest_burning",
 "slots": [["छाती", "सीने", "chhati"], ["जलन", "सड़न", "साड़"]],
 "window": 4, "ordered": false, "negatable": true, "verified": false}
```

`concepts.json` also carries `may_mean`: for *jee uchatna* it lists *loss of appetite, nausea, low mood*. That list is shown to the doctor only; the app never asks the patient about it.

### 2.2 The spreadsheets: evidence and candidates, not the live vocabulary

The spreadsheets are real data with real problems, which shaped how they are used:

- **Punjabi** (`punjabi_symptoms_english.xlsx`): 1,553 rows, 1,097 distinct English meanings. **764 rows are broken**: Devanagari letters are mixed into Gurmukhi words, so they cannot be repaired by shifting letters. Only **789 clean rows** are usable. The English column is clean and is treated as the source of truth. Most rows are clinical fragments ("Bloating after eating"), not how patients speak.
- **Haryanvi** (`haryanvi_symptoms_english.xlsx`): 277 rows. Rows 2 to 97 are hand-written phrases from the team's own list (`manual`); the other 181 are AI-written drafts (`ai_draft`), not checked by a native speaker.
- **Marathi** (`marathi_symptoms_english.xlsx`): 1,946 rows, all clean Devanagari. Imported the same way; the loaded Marathi pack is hand-written and matched **exactly** (no fuzzy matching), because Marathi glues endings to words and fuzzy matching read "शिकतो" (studies) as "शिंकतो" (sneezes).

A developer tool, `server/scripts/import_dataset.py`, reads a spreadsheet and produces files for *humans to review*:

```
spreadsheet row  ->  review CSV (clean / broken, reviewer fixes text, ticks "ok")
English label    ->  concept_clusters.csv  (rule-based grouping into symptoms, e.g. body part + sensation)
patient-language side -> mined candidate words  ->  packs/<lang>_candidates.json   (never loaded by the app)
clean rows       ->  data/eval/<lang>_dataset.jsonl  (a regression test set)
```

**A lesson that changed the design.** The first version wrote the mined words straight into the live packs. The mined words contained everyday words (ਗਈ "went", ਸਵੇਰ "morning", "मन्नै" "to me"), so ordinary sentences produced false symptoms: "my mother went to hospital" showed *Loss of appetite*. The fix:

1. Mined entries go **only** to `*_candidates.json`, which the runtime never loads (a test enforces this).
2. The live `pa.json` is the Punjabi twin of `hi.json`, hand-written. A word enters it only if it is standard vocabulary the author is certain of, or appears in at least **3 clean spreadsheet rows** whose English text matches (that is how the spreadsheet still helps: as *evidence*).
3. A **stopword guard** makes the loader refuse to start if an everyday word could create a symptom on its own.

So the spreadsheets help by (a) suggesting words and symptom groupings for a reviewer, (b) giving evidence for which words are real, and (c) providing hundreds of test rows.

### 2.3 The evaluation sets: the safety net

| File(s) | Rows | Purpose |
|---|---|---|
| `everyday_{hi,hr,pa,mr}.jsonl` | 67 / 65 / 65 / 71 | Ordinary sentences with **no symptom** ("my mother went to hospital", "I took the medicine"). Must match **nothing**. This is the first number on `/eval`; the build fails above 0. |
| `filler_{hi,hr,pa,mr}.jsonl` | 10 each | A real complaint wrapped in time and filler words ("मन्नै सुबह तै ताप सै"). Must give **only** the listed symptom, with the right words highlighted. |
| `{hi,hr,pa,mr}_speech.jsonl` | 27 / 28 / 28 / 30 | Hand-written first-person sentences. Measures recall. |
| `negatives.jsonl` | 24 | More no-symptom sentences. |
| `pa_dataset.jsonl`, `hr_dataset.jsonl`, `mr_dataset.jsonl` | 597 / 216 / 1,337 | Rows made from the spreadsheets. A regression guard only: the words were mined from the same rows, so it is not a fair test. |
| `test_sentences.jsonl` | 30 | The team's original Haryanvi sentences, compared with plain machine translation (plain translation got 11 of 30 right; the lexicon gets 30 of 30). |

Current results: **0 false symptoms on everyday sentences in all four languages; 100% recall on the speech sets.** All these sentences were written by an AI, not recorded from patients, and have not been checked by native speakers. That is stated honestly on the `/eval` page.

---

## 3. System overview

```
 Patient (browser, /patient)                          Doctor (browser, /doctor)
   React + TypeScript + Tailwind                        React + TypeScript + Tailwind
        |                                                    |
        |  HTTPS /api/*                                      |  HTTPS /api/* (Bearer token)
        +---------------------------+------------------------+
                                    v
                      FastAPI server (one Docker container, port 8000)
        routers: sessions | speech | doctor | rx | auth | config | eval
        pipeline (no network): normalise -> lexicon -> extract -> intents -> run -> summary
        providers: sarvam.py (speech to text, text to speech), translate.py
        pdf.py (fpdf2 + HarfBuzz shaping)       PostgreSQL (Docker `db` service; SQLite file without Docker)
                                    |
                                    v
                      Sarvam AI (optional; only external service)
                 speech to text | text to speech | translation
```

- **One container.** The React app is built into static files and served by FastAPI, so `docker compose up --build` runs everything at <http://localhost:8000>.
- **No key needed to start.** Without `SARVAM_API_KEY` the app is **typing-only**: mic buttons are disabled with "Voice needs a Sarvam key. You can type instead.", nothing is spoken, and there is no English gist or machine translation. Symptom matching, ready-made questions, prescriptions and the PDF all still work.
- **Sarvam is the only outside service**, and the key stays on the server; the browser never calls Sarvam directly.
- **Language codes.** Our codes are `hi`, `hr`, `pa`, `mr`. Haryanvi has no Sarvam code, so Haryanvi patients are transcribed, spoken to and translated as Hindi (`hi-IN`); the Haryanvi *matching* still uses Haryanvi words. (`hr` is never used as an HTML `lang` value, because that means Croatian; the screens use `hi`.)

---

## 4. The patient journey, step by step

### Step 1: choose a language and sign in
`/patient` starts with big buttons (हिन्दी / हरियाणवी / ਪੰਜਾਬੀ) written in each script. The choice is stored on the visit (`Session.language`) and cannot change during it. The patient gives a name and age (and optionally sex) and receives a **token number**. All patient-facing text comes from `web/src/i18n/hi.ts` and `pa.ts`, and prompts are read aloud when voice is on.

### Step 2: speak (or type) the problem
- The mic records audio in the browser (`wavRecorder`) and posts it to `POST /api/stt` with the language.
- The server calls Sarvam **twice in parallel**: once to transcribe in the spoken language (so the doctor can see the patient's own words) and once in translate mode to get an **English gist**.
- The patient sees their words appear on screen. The app only listens; it never quizzes the patient.
- With no key, the patient types instead, and the text box is on every voice screen.

### Step 3: each utterance goes through the pipeline
`POST /api/sessions/{id}/utterances` stores the utterance and runs `server/app/pipeline/run.py` (section 5). It records the symptoms found, any "that's all" or "tell me a medicine" intent, and returns a short reply in the patient's language (for example *"ਠੀਕ ਹੈ, ਹੋਰ ਕੁਝ?"*).

### Step 4: send to the doctor
The patient presses **Send to doctor**. Until then the kiosk keeps what they said (each line is only previewed, for the highlights) and the doctor sees nothing; saying "बस" does not send. The lines are saved together with the visit joining the queue. The visit changes from `intake` to `waiting` and gets a `submitted_at` time. The patient then sees their queue position ("N patients before you").

If the patient asks for medicine ("दवा बता दो"), the app only says *the doctor will decide* and tells the doctor they asked.

### Step 5: wait, then answer the doctor's questions
When the doctor opens the visit the patient sees "the doctor is reading your details". When the doctor sends a question, it appears on the patient's screen **in their language** and is read aloud. For ready-made Yes/No or choice questions the patient can tap an option; any question can be answered by voice or typing. Their answer is kept in their own words and translated to English once for the doctor.

### Step 6: the prescription
When the doctor sends the prescription, the patient screen shows each medicine with morning / afternoon / night marked, the advice, and a come-back line, all **in the patient's language** (Hindi for Haryanvi patients) and read aloud. A green button downloads the PDF slip. A "home" button starts the next patient.

---

## 5. What happens inside one utterance (the matching pipeline)

Everything below is deterministic Python in `server/app/pipeline/`. Example input from a Punjabi patient: **"ਮੈਂ ਸਵੇਰ ਤੋਂ ਬਿਮਾਰ ਹਾਂ ਅਤੇ ਸਿਰ ਵਿੱਚ ਦਰਦ ਹੈ"** ("I have been sick since morning and I have a headache").

1. **Normalise** (`normalise.py`). Split into tokens on any punctuation (including the danda and hyphens), unify spelling variants (nukta and chandrabindu removed; ै = े, ौ = ो, ਣ = ਨ, ਲ਼ = ਲ), lowercase. For Haryanvi only, swap dialect words for Hindi ones (`dialect_hr.json`). Every token remembers its exact character span in the original text, which is what lets the doctor's screen highlight the patient's real words.
2. **Match** (`lexicon.py`). For each token, find lexicon words that match: similarity of 85 or more (rapidfuzz); words shorter than 5 characters must match **exactly**. An entry matches when one word from **every slot** is found within its window. Modifier words (a duration, "very", "से") do not count toward the window, and a clause breaker (लेकिन, ਪਰ, अर) stops a match from spanning two clauses. Overlaps are resolved by longer span, then higher score; one finding per concept.
3. **Negation.** A negation word (नहीं, कोनी, ਨਹੀਂ) within two words of the match, and not across a clause breaker, marks the finding **denied**: "बुखार नहीं है" becomes *Denies: fever*, not a symptom.
4. **Extract** (`extract.py`). Duration ("तीन दिन से" gives *3 days*; "ਸਵੇਰ ਤੋਂ" gives *since this morning*), pattern (*on and off*, *constant*), severity (*severe*, *mild*) and body side, all read from `modifiers/<lang>.json` so every language shares the same code.
5. **Intents** (`intents.py`). Whole-word matching only: "बस" ends the visit only if it is the last word or the utterance is short and the next word is not a postposition. So **"बस में चक्कर आता है" (a bus) is a symptom (dizziness), not "I'm done"**. Longer goodbyes ("बस इतना ही बताना है") count only when no symptom was said.
6. **Store and reply** (`run.py`). Save the utterance, the English gist and one `Finding` per concept (status `confirmed`, `ambiguous` or `denied`; `verified` false for everything not yet checked by a native speaker). Return the short reply in the patient's language.

**The Punjabi example, result:** only **Headache** (words "ਸਿਰ ਵਿੱਚ ਦਰਦ", *since this morning*). The words "sick" (ਬਿਮਾਰ) and "morning" (ਸਵੇਰ) are on the stopword list and no entry can start from them, so no false nausea or vomiting appears.

### Safety guards built into the data
- **Stopword guard.** At load time the app **refuses to start** if a stopword is a one-word symptom or sits in the first (body-part) slot of an entry, or if a single-word symptom appears in an everyday test sentence.
- **Candidates are never loaded** (a test checks it, and that every loaded entry is hand-written).
- **Hindi and Punjabi packs must cover the same concepts** (a test fails otherwise). Haryanvi loads Hindi first, plus three Haryanvi-only concepts.
- **Everything not checked by a native speaker is `verified: false`** and shows an **"unverified"** tag on the doctor's screen.

---

## 6. The doctor journey, step by step

### Sign in and queue
`/doctor/login` (a one-click demo doctor exists for judges and tests). The dashboard lists visits **first come, first served** by `submitted_at` (visits being read first, then waiting visits oldest first, then patients still speaking). There is no urgency ranking: the app does not rank by how serious a patient sounds. Each row shows the token, language badge, main complaint and waiting time.

### Read the history
Opening a visit (`status: in_consult`) shows:

- **Chief complaint:** the first thing the patient said that was not denied, with its duration, e.g. *Headache, since this morning*.
- **Symptom table:** English label, the patient's exact words highlighted, duration, pattern, severity, an "unverified" tag, and for ambiguous phrases one muted line **"May mean: loss of appetite, nausea, low mood"**. Denied symptoms are listed apart as **"Denies: fever"**.
- **Full transcript:** each line with its English gist labelled "Machine translation, may be wrong".
- The doctor can correct a label or duration on any finding.

### Ask questions
- **Ready-made questions** (`data/consult/questions.json`) carry English, Hindi, Punjabi and Marathi text, with Yes/No or choice buttons for the patient.
- **Custom questions:** the doctor types or dictates in English; the server translates English to the patient's language (Hindi, Punjabi or Marathi) with Sarvam, using a formal register so there is no Hinglish. Without a key, custom English needs a Hindi version instead.
- The panel always shows which language the patient will hear. One question is open at a time.

### Read the answer
The patient's answer arrives in their own words with an English translation, and the same English appears on the question card and in the transcript. Symptoms mentioned in an answer are also added to the history.

### Write the prescription
The doctor fills medicine rows by hand: name, strength, dose count, form, **time-of-day buttons** (morning / afternoon / night, shown as 1-0-1), food timing and days. Advice comes from a checklist (`data/consult/advice.json`) plus optional custom advice (translated to Hindi, and to Punjabi for Punjabi patients). A follow-up in days is optional. A **live preview** shows exactly what the patient will hear, in the patient's language.

Sending the prescription (`POST /api/sessions/{id}/rx/approve`) is the **only way a visit closes** (`status: done`).

---

## 7. The prescription text and the PDF

- **Sentence patterns** live in `data/rx/rx_templates.json` (a `hi` and a `pa` section: frequency, food timing, form, counts, duration). `rx_explain.py` builds *"Paracetamol 500 mg की एक गोली, दिन में तीन बार, खाना खाने के बाद, 3 दिन तक।"* or its Punjabi twin. The server always builds both languages; the screens choose by the visit language.
- **The PDF** (`pdf.py`, fpdf2 plus HarfBuzz) is English plus the patient's language. Font and shaping follow the language: Mukta and Tiro with Devanagari shaping for Hindi and Haryanvi, Noto Sans Gurmukhi with Gurmukhi shaping for Punjabi (so vowel signs and conjuncts sit correctly). It prints the symptoms with the patient's own words, the Rx table with morning / afternoon / night marked, the advice, and the follow-up, with times in IST. If custom advice has no Punjabi translation (no key), the PDF prints the doctor's English instead of boxes.
- The footer says the slip was written by the doctor and that the app does not diagnose or prescribe.

---

## 8. Data model and visit lifecycle

Tables (PostgreSQL in Docker, SQLite without it; SQLModel): `Doctor`, `AuthToken`, `Session` (the patient visit), `Utterance`, `Finding`, `DoctorQuestion`, `Prescription`. A tiny forward-only migration adds new columns to older databases, so upgrading never needs a fresh file.

```
intake  --(patient presses send)-->  waiting  --(doctor opens)-->  in_consult
                                                                            |
                                                      (doctor sends the prescription)
                                                                            v
                                                                          done
```

(`seen` is a legacy status from older builds; it is no longer set.)

Main endpoints:

| Who | Endpoint | Does |
|---|---|---|
| Patient | `POST /api/sessions` | start a visit (name, age, language), get a token |
| Patient | `POST /api/stt`, `POST /api/tts` | speech to text with English gist; text to speech (need a key) |
| Patient | `POST /api/sessions/{id}/utterances` | run the pipeline, get the reply |
| Patient | `POST /api/sessions/{id}/finish` | send the visit to the doctor |
| Patient | `GET /api/sessions/{id}/state` | live state: queue position, open question, prescription |
| Patient | `POST /api/sessions/{id}/questions/{q}/answer` | answer by tap, voice or text |
| Patient | `GET /api/sessions/{id}/prescription.pdf` | the slip |
| Doctor | `GET /api/doctor/queue`, `/completed`, `/stats` | queue and numbers |
| Doctor | `GET /api/doctor/sessions/{id}` | the English history |
| Doctor | `POST /api/doctor/sessions/{id}/open`, `/questions` | open a visit, ask a question |
| Doctor | `PATCH /api/doctor/findings/{id}` | correct a finding |
| Doctor | `POST /api/doctor/rx/preview`, `/api/sessions/{id}/rx/approve` | preview and send the prescription |
| Anyone | `GET /api/config`, `/api/eval` | voice on or off; evaluation results |

---

## 9. Testing, evaluation and how to extend

**Tests** (`cd server && pytest -q`, about 150 tests): matching (including every spec sentence, spelling variants, window and clause rules, negation, intents), the stopword guard, candidates-not-loaded, concept parity across languages, the evaluation thresholds (a lexicon edit that breaks matching fails CI), the API flows, the PDF (correct fonts and every Gurmukhi character present in the font), Sarvam request shape (mocked), and the old-database migration. `server/scripts/smoke_sarvam.py` makes real Sarvam calls on a developer machine to confirm the request fields still work (it never prints the key).

**Evaluation:** `python server/scripts/run_eval.py` writes `var/eval.json`; the `/eval` page shows the four languages side by side, with *false symptoms per 100 everyday sentences* as the first number.

**Run it:**
```bash
docker compose up --build        # http://localhost:8000, works with an empty .env
# optional: put SARVAM_API_KEY in .env to switch on voice, the English gist and translation
```

**Add words to a language** (a reviewer's job): look at `packs/<lang>_candidates.json`, move good entries into `packs/<lang>.json` by hand, keep `verified: false` until a native speaker confirms, run `pytest` (the guards will refuse bad words).

**Add a new language.** Marathi was added this way (see `docs/DECISIONS.md`, "Marathi"). A language is only "live" when all of the following exist:

1. Sarvam language code mapping (`server/app/languages.py`) and confirmation that speech-to-text, text-to-speech and translation work for it.
2. A reviewed pack, modifier file and stopword file, plus a dialect map if needed.
3. The patient strings in `web/src/i18n/`, a font if the script needs one, and the PDF font and shaping.
4. Template translations for questions, advice and prescription phrases.
5. Evaluation sets: speech, everyday and filler sentences, all passing.
6. Then add the entry to the `languages` list in `web/src/content/site.ts` with `status: "live"` (the homepage reads everything from that list). Until then keep it out.

`import_dataset.py` accepts `--lang pa`, `hr` or `mr`; a new language needs one line in its `FILES` table.

---

## 10. What is not finished (be honest in the demo)

- **No native-speaker review yet.** All Punjabi and Haryanvi words, the Punjabi screen text, the question, advice and prescription templates, and every evaluation sentence were written by an AI. Everything is `verified: false`. A Punjabi reader and a Haryanvi speaker should check the words that appear in the demo video.
- **The recall numbers describe AI-written sentences,** not recorded patients. Real speech, accents and Sarvam transcription errors will behave differently.
- **Haryanvi speech** is transcribed by Sarvam as Hindi, so unusual Haryanvi words may be written in an unexpected way. The matcher folds common variants (such as दुखै and दुखे), but coverage is limited.
- **Remote use** (a patient at a village health post, the doctor far away) works in principle because the two screens only talk through the server, but it has not been tested over a real network or a hosted deployment.
- **Not a medical device.** In an emergency, call 108.
