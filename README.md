# Lakshan Setu — लक्षण सेतु

> **Voice-first symptom bridge for Hindi & Haryanvi patients**

A patient speaks their symptoms in Haryanvi or Hindi. The app maps dialect phrases to English symptoms, asks one follow-up question, and flags danger signs. The doctor gets a one-screen English history with the patient's own words beside each symptom — ready before the consult begins.

**The doctor decides. The app listens and explains.**

---

## Demo

<!-- Add YouTube link once the video is recorded -->
> 🎬 **Demo video:** _coming Nov 30, 2026 — recorded on `/demo`_

| Patient kiosk | Doctor history |
|---|---|
| ![Patient kiosk — mic button, live Devanagari transcript, phrase chips](docs/screenshots/kiosk.png) | ![Doctor history — red-flag banner, symptom table, patient's words](docs/screenshots/doctor.png) |

<!-- Add screenshots: take them from /demo with seed_demo.py running -->

---

## Quick start

Requires **Docker** and **Docker Compose**. No API keys needed.

```bash
git clone https://github.com/your-org/lakshan-setu
cd lakshan-setu
docker compose up --build
```

Open **[http://localhost:8000](http://localhost:8000)** in **Chrome or Edge** (required for the browser's Web Speech API).

> **Firefox:** voice input is not supported — a typed fallback appears automatically.

---

## Architecture

```
Patient speaks (Hindi / Haryanvi)
        │
        ▼
  [Browser STT]  ──── Free mode (hi-IN, Web Speech API)
  [Sarvam STT]   ──── Sarvam mode (saaras:v4, requires API key)
        │
        ▼
  POST /api/sessions/{id}/utterances
        │
        ▼ server/app/pipeline/
  ┌─────────────────────────────────────────────────────┐
  │  1. normalise.py   Unicode NFC, Haryanvi → Hindi     │
  │  2. lexicon.py     rapidfuzz match (threshold 85)    │
  │  3. extract.py     duration, pattern, severity       │
  │  4. intents.py     "बस" / "दवा बता" / "फिर से"       │
  │  5. red_flags.py   chest pain + sweating → red alert │
  │  6. followup.py    one question per ambiguous phrase  │
  │  7. run.py         TurnResult → patient kiosk        │
  │  8. summary.py     History → doctor screen           │
  └─────────────────────────────────────────────────────┘
        │                           │
        ▼                           ▼
  Patient kiosk              Doctor dashboard
  (spoken + shown)           (queue + history)
        │
   Doctor asks a follow-up (ready-made bilingual, or typed/spoken in Hindi)
        │            ▲
        ▼            │ answer by tap or voice (re-checked for red flags)
   Patient screen shows + speaks the question
        │
   Doctor writes medicines (1-0-1 pattern, food timing, days)
        │
        ▼ server/app/pipeline/
  rx_parse.py → rx_explain.py → Hindi lines + morning/afternoon/night slots
        │
   Patient hears "धन्यवाद", sees the medicines, downloads a bilingual PDF (server/app/pdf.py)
```

One container: FastAPI serves `/api` and the built React app at `/`. SQLite database in `./var/`.

---

## Routes

| URL | Who uses it |
|-----|-------------|
| `/` | Homepage: the idea, how it works, stories, demo video, team |
| `/patient` | Patient kiosk: name + age, then speak; waits for the doctor, answers questions, gets medicines + PDF |
| `/doctor/login` | Doctor sign in / create account, or one-click demo doctor |
| `/doctor` | Doctor dashboard: urgent first, live counts, finished visits |
| `/doctor/:id` | Consult: history with the patient's words, ask the patient, prescribe |
| `/demo` | Both screens side by side, signed in as the demo doctor. Record the video here |
| `/eval` | Lexicon accuracy vs plain translation |

**Demo doctor account:** `demo@lakshansetu.in` / `demo1234` (the sign-in page has a one-click button). Turn it off with `DEMO_DOCTOR=0`.

### The visit, step by step

1. **Patient signs in** with name and age (gender optional) at `/patient`. Big buttons, prompts read aloud.
2. **Patient speaks.** Live Devanagari transcript; lexicon matches are highlighted; the app asks at most two of its own questions when a phrase is ambiguous. Red flags show on both screens at once.
3. **Send to doctor** (button, or say "बस" / "हो गया"). The patient sees their queue position, then "the doctor is reading" when a doctor opens the visit.
4. **Doctor asks.** One tap on a ready-made question (English + Hindi), or a custom one typed or spoken in Hindi. It appears on the patient's screen and is read aloud. Yes/no and choices are one tap; spoken answers are run through the pipeline again, so a new danger sign still raises an alert.
5. **Doctor prescribes.** Dose pattern (1-0-1), food timing, days, advice, follow-up date, with a live preview of the Hindi the patient will hear.
6. **Patient hears "धन्यवाद"**, sees each medicine with morning / afternoon / night marked, and is told to press the green button to **download the PDF slip**.

---

## Accuracy

Run the evaluation script to score the lexicon against 30 test sentences:

```bash
python server/scripts/run_eval.py
```

Then open **[http://localhost:8000/eval](http://localhost:8000/eval)**.

| System | Correct / 30 | Accuracy |
|--------|-------------|---------|
| **Lakshan Setu** | 30 / 30 | **100%** |
| Plain translation | 11 / 30 | 37% |

Haryanvi phrases like _"ताप आवे"_, _"माथा भन्ना"_, _"जी उचटता"_, _"गश आना"_ are misidentified or missed entirely by plain translation. Lakshan Setu catches all of them via the dialect lexicon.

> Replace `data/eval/test_sentences.jsonl` with your own recorded sentences to get real numbers.

---

## Environment variables

All optional. The app runs in **Free mode** with no `.env` file at all.

```bash
cp .env.example .env
# edit .env and add only the keys you want
```

| Variable | Default | Description |
|---|---|---|
| `SARVAM_API_KEY` | — | Enables Sarvam STT/TTS mode. Get one at [sarvam.ai](https://www.sarvam.ai/) |
| `SARVAM_STT_MODEL` | `saaras:v4` | Sarvam speech-to-text model |
| `SARVAM_TTS_MODEL` | `bulbul:v3` | Sarvam text-to-speech model |
| `SARVAM_TTS_SPEAKER` | `shubh` | Sarvam TTS voice — `shubh` (male) or `ishita` (female) |
| `LLM_BASE_URL` | — | Optional OpenAI-compatible endpoint, used only to translate the doctor's free-text English questions when there is no Sarvam key. Never used for symptoms or red flags |
| `LLM_API_KEY` | — | LLM API key (leave blank to keep the LLM off) |
| `LLM_MODEL` | — | e.g. `sarvam-105b` with `LLM_BASE_URL=https://api.sarvam.ai/v1` |
| `DEMO_DOCTOR` | `1` | Creates the demo doctor account. Set `0` for a real deployment |
| `DATABASE_URL` | `sqlite:///./var/db.sqlite3` | SQLite path (created automatically; older databases are upgraded on start) |

### Free mode vs Sarvam mode

| | Free (default) | Sarvam (`SARVAM_API_KEY` set) |
|---|---|---|
| Speech-to-text | Browser Web Speech API, live words | Sarvam `saaras:v4`, transcript after you stop |
| Text-to-speech | Browser `speechSynthesis`, Hindi voice | Sarvam `bulbul:v3`, natural Hindi voice |
| English gist | — | Added beside phrases the lexicon missed |
| Doctor's questions | Ready-made bilingual list, or typed/spoken in Hindi | Also free text in English, translated by Sarvam Translate |
| Lexicon & red flags | ✅ same | ✅ same |

---

## Development

```bash
# Backend (Python 3.12)
cd server
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000

# Frontend (Node 20+)
cd web
npm install
npm run dev        # proxies /api to :8000
```

### Run tests

```bash
cd server
pytest
```

### Seed demo patients

```bash
python server/scripts/seed_demo.py
```

Creates three patients waiting for the doctor (one green, one amber, one red) so the dashboard is not empty when you record the demo video on `/demo`.

---

## Make the homepage yours

Everything editable lives in **`web/src/content/site.ts`**:

- `founders`: names, roles, two-line backgrounds, LinkedIn/GitHub links. Put photos in `web/public/founders/` (square JPG/PNG, at least 600 px) and set `photo` to e.g. `/founders/yash.jpg`. Initials show until a photo exists.
- `demoYoutubeId`: after uploading the video, paste the id (the part after `v=`). The homepage embeds it.
- `repoUrl`: your public GitHub link for the footer.
- `heroExamples` and `stories`: the examples on the homepage, built from the lexicon.

---

## Safety note

**This app never diagnoses or prescribes.**

- Symptom matching, follow-up questions, and red-flag rules come entirely from `data/lexicon/*.json`. No AI, no network calls inside `server/app/pipeline/`.
- Lexicon entries not yet confirmed by a clinician are tagged **"unverified"** on the doctor's screen.
- Red-flag alerts use words and an icon — never colour alone.
- The explain-back only repeats what the doctor wrote, in simple Hindi from `data/rx/hindi_templates.json`. The doctor sees the preview before sending.
- The doctor's ready-made questions and advice live in `data/consult/*.json`, each with English and Hindi.
- Nothing in this app constitutes medical advice. It is a communication aid for a consult already in progress.

---

## Repo layout

```
lakshan-setu/
├── data/
│   ├── lexicon/          # phrases.json, red_flags.json, symptoms.json, dialect_normalise.json
│   ├── rx/               # hindi_templates.json (prescription → Hindi)
│   ├── consult/          # questions.json, advice.json (doctor → patient, bilingual)
│   └── eval/             # test_sentences.jsonl
├── server/
│   ├── app/
│   │   ├── pipeline/     # normalise → lexicon → extract → followup → red_flags → summary, consult, rx_*
│   │   ├── providers/    # sarvam.py (STT/TTS), translate.py (optional, Sarvam or LLM)
│   │   ├── routers/      # auth, sessions, doctor, speech, rx, eval
│   │   ├── pdf.py        # bilingual prescription slip (fpdf2 + HarfBuzz)
│   │   └── assets/fonts/ # Mukta + Tiro Devanagari Hindi (SIL OFL)
│   └── scripts/          # run_eval.py, seed_demo.py
├── web/src/
│   ├── content/site.ts   # homepage text, founders, demo video id
│   ├── pages/            # Home, patient/*, doctor/*, Demo, Eval
│   ├── components/       # patient/*, doctor/* (AskPanel, PrescribePanel), FollowUpCard, …
│   └── lib/voice/        # browserStt, wavRecorder, speak, useVoice, useDictation, useSpeaker
├── var/                  # SQLite DB and eval results (git-ignored)
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

---

## Out of scope

Diagnosis or prescribing by the app, patient accounts (patients sign in with name and age only), ABHA / hospital-record integration, a native mobile app, and languages beyond Hindi and Haryanvi. All listed in the pitch deck.

---

## License

MIT © 2026 Yash Sangwan
