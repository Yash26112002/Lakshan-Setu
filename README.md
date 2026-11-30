# Lakshan Setu — लक्षण सेतु

> **Voice-first symptom bridge for Hindi, Haryanvi, Punjabi & Marathi patients**

A patient picks Hindi, Haryanvi, Punjabi or Marathi and speaks (or types) their symptoms. The app maps their phrases to English symptoms and keeps their exact words beside each one. The doctor gets a one-screen English history — ready before the consult begins — and asks any questions herself; the patient hears them in their own language.

**The doctor decides. The app listens and explains.**

---

## Demo

<!-- Add YouTube link once the video is recorded -->
> 🎬 **Demo video:** _coming Nov 30, 2026 — recorded on `/demo`_

| Patient kiosk | Doctor history |
|---|---|
| ![Patient kiosk — mic button, live transcript, phrase chips](docs/screenshots/kiosk.png) | ![Doctor history — symptom table, patient's words](docs/screenshots/doctor.png) |

<!-- Add screenshots: take them from /demo with seed_demo.py running -->

---

## Quick start

Requires **Docker** and **Docker Compose**. No API keys needed to start.

```bash
git clone https://github.com/your-org/lakshan-setu
cd lakshan-setu
cp .env.example .env
```

1. Optional: add a Sarvam key (`SARVAM_API_KEY`) to `.env` to switch voice on. Nothing else is needed: with `.env` as copied, the app uses a SQLite file in `./var`, the demo doctor is on, and patients type until a key is added. `.env` is git-ignored and is never copied into the image: the app reads it when the container starts.
2. `docker compose up --build`, then open **[http://localhost:8000](http://localhost:8000)**. The first log line from the app says which database it is using (host and name, never the password), and `http://localhost:8000/api/health` shows `"database": "ok"`.
3. Sign in as the demo doctor with the one-click button (`demo@lakshansetu.in` / `demo1234`). Demo patients (dev database only): `docker compose exec app python scripts/seed_demo.py`.

- **Demo doctor:** on unless `DEMO_DOCTOR=0`. A live server sets `APP_ENV=production`, which refuses to start until `DEMO_DOCTOR=0`, so the public demo login can never reach real patients.
- **The team's Supabase database:** put its Session pooler URL in `DATABASE_URL` (Supabase > Connect > Session pooler, port 5432). Ask the team for it privately.
- **A local PostgreSQL instead:** `docker compose --profile localdb up --build`, with `DATABASE_URL=postgresql+psycopg://lakshan:<POSTGRES_PASSWORD>@db:5432/lakshan` and `POSTGRES_PASSWORD` in `.env`.
- **Connections:** each app process keeps at most 5 open (pool of 3, 2 extra). If you run uvicorn with several workers, connections = workers x 5; a free Supabase project allows about 60 in all.
- **SSL:** for a hosted database `sslmode=require` is added for you. If the app cannot reach the database it logs "Could not connect to the database. Check DATABASE_URL in .env (use the Session pooler string)." and stops.

> **A Sarvam key is needed for voice, the English gist and translation.** Speech-to-text, the spoken replies and questions, the English gist under each transcript line, and the translation of the doctor's typed English into Hindi, Punjabi or Marathi all come from Sarvam. **Without `SARVAM_API_KEY` the app is typing-only**: the mic buttons are disabled with the line "Voice needs a Sarvam key. You can type instead.", every voice screen has a text box, nothing is spoken, and there is no English gist or machine translation. Symptom matching, the ready-made questions and advice, prescriptions and the PDF all still work. Add the key to `.env` to switch voice on.

---

## Architecture

```
Patient picks a language (Hindi / Haryanvi / Punjabi / Marathi), then speaks or types
        │
        ▼
  [Sarvam STT]  POST /api/stt   transcript + English gist (run in parallel)
        │        (no key: the patient types instead)
        ▼
  POST /api/sessions/{id}/utterances
        │
        ▼ server/app/pipeline/
  ┌─────────────────────────────────────────────────────┐
  │  1. normalise.py   Unicode NFC, Haryanvi → Hindi (hr)│
  │  2. lexicon.py     slot match per word (rapidfuzz)   │
  │  3. extract.py     duration, pattern, severity       │
  │  4. intents.py     "बस" / "दवा बता" / "फिर से"       │
  │  5. run.py         record it, short spoken reply     │
  │  6. summary.py     History → doctor screen           │
  └─────────────────────────────────────────────────────┘
        │                           │
        ▼                           ▼
  Patient kiosk              Doctor dashboard
  (spoken + shown)           (queue, first come first served)
        │
   Doctor asks a question (ready-made, or typed/spoken in English and translated)
        │            ▲
        ▼            │ answer by voice (or typing), translated to English for the doctor
   Patient screen shows + speaks the question in their language (Sarvam TTS)
        │
   Doctor writes medicines (1-0-1 pattern, food timing, days)
        │
        ▼ server/app/pipeline/
  rx_explain.py → Hindi, Punjabi or Marathi lines + morning/afternoon/night slots
        │
   Patient hears "धन्यवाद", sees the medicines, downloads a bilingual PDF (server/app/pdf.py)
```

Two containers: the app (FastAPI serves `/api` and the built React app at `/`) and PostgreSQL (`db`, data in the `pgdata` Docker volume). Without Docker the app uses a SQLite file in `./var/` instead.

---

## Routes

| URL | Who uses it |
|-----|-------------|
| `/` | Homepage: the idea, how it works, stories, demo video, team |
| `/patient` | Patient kiosk: pick a language, name + age, then speak; waits for the doctor, answers questions, gets medicines + PDF |
| `/doctor/login` | Doctor sign in / create account, or one-click demo doctor |
| `/doctor` | Doctor dashboard: first come, first served, live counts, finished visits |
| `/doctor/:id` | Consult: history with the patient's words, ask the patient, prescribe |
| `/demo` | Both screens side by side, signed in as the demo doctor. Record the video here |
| `/eval` | Lexicon scores for Hindi, Haryanvi, Punjabi and Marathi |

**Demo doctor account:** `demo@lakshansetu.in` / `demo1234` (the sign-in page has a one-click button). Turn it off with `DEMO_DOCTOR=0`.

### The visit, step by step

1. **Patient picks a language** (हिन्दी, हरियाणवी or ਪੰਜਾਬੀ), then signs in with name and age (gender optional) at `/patient`. Big buttons, prompts read aloud.
2. **Patient speaks.** The transcript appears in Devanagari or Gurmukhi and lexicon matches are highlighted. The app only listens: it never asks the patient a question of its own. Nothing reaches the doctor yet: the kiosk keeps the lines.
3. **Send to doctor** (the green button; saying "बस" no longer sends). Everything the patient said reaches the doctor now, together. The patient sees their queue position, then "the doctor is reading" when a doctor opens the visit.
4. **Doctor asks.** One tap on a ready-made question, or a custom one typed or spoken in English. It appears on the patient's screen in their language and is read aloud. For a ready-made question the patient can tap Yes / No or one of its choices; any question can be answered by voice or typing. The answer is sent only when the patient presses the green **send to doctor** button; it then reaches the doctor in the patient's words plus an English translation, which also appears on that line of the full transcript.
5. **Doctor prescribes.** Dose pattern (tap morning / afternoon / night, shown as 1-0-1), food timing, days, advice, follow-up date, with a live preview of the Hindi the patient will hear. Sending the prescription is the only way to close a visit.
6. **Patient hears "धन्यवाद"**, sees each medicine with morning / afternoon / night marked, and is told to press the green button to **download the PDF slip**.

---

## How symptoms are found (lexicon v2)

```
data/lexicon/
  concepts.json         one entry per symptom, language-neutral: id, English label, system, may_mean
  packs/hi.json         Hindi words        packs/hr.json  Haryanvi additions on top of Hindi
  packs/pa.json         Punjabi words      packs/mr.json  Marathi words (matched exactly: see below)
  modifiers/{hi,hr,pa}.json   negation, severity, pattern, number and duration words
  dialect_hr.json       Haryanvi -> Hindi word swaps (Haryanvi patients only)
  stopwords/{hi,hr,pa}.json   everyday words that may never start a symptom (the loader refuses to start otherwise)
```

A pack item is a list of **slots** of synonyms:

```json
{"concept": "chest_burning",
 "slots": [["छाती", "सीने", "chhati"], ["जलन", "सड़न", "साड़"]],
 "window": 4, "ordered": false, "negatable": true, "verified": false}
```

The concept is found when one word from every slot sits within `window` words. Words are compared one at a time (similarity 85 or more; words under 5 characters must match exactly). A negation word next to the match ("बुखार **नहीं** है", "ਬੁਖ਼ਾਰ **ਨਹੀਂ** ਹੈ") turns it into "Denies: fever" on the doctor's screen. `may_mean` is a note for the doctor only; the app never asks the patient about it.

Haryanvi patients are transcribed as Hindi by Sarvam, so the `hr` pack loads on top of `hi` and both spellings match.

**Marathi** is matched **exactly** (`"exact": true` on every entry): Marathi glues endings to words, and a fuzzy match turned "शिकतो" (studies) into "शिंकतो" (sneezes). Every ending that should count is listed in `packs/mr.json`; add the ones a reviewer finds missing. "सकाळपासून" (since morning) and "दिवसांपासून" (for days) are listed whole in `modifiers/mr.json`.

### Adding words from a spreadsheet (developer machine)

Spreadsheets live in `data/source/` (not copied into the Docker image). One tool reads both:

```bash
python server/scripts/import_dataset.py --lang pa                  # review files only
python server/scripts/import_dataset.py --lang hr --manual-rows 96 --write
python server/scripts/import_dataset.py --lang mr --write           # Marathi
python server/scripts/import_pa_dataset.py --translate             # Punjabi; needs SARVAM_API_KEY
```

It writes `data/source/<lang>_review.csv` (a reader fixes `final_<lang>` and ticks `ok`; only `clean` or `ok=1` rows are used), `concept_clusters.csv` (English label to concept, edit and set `reviewed=1`), and with `--write` `packs/<lang>_candidates.json`, `concept_candidates.json` and `data/eval/<lang>_dataset.jsonl`. **The running app never loads the `*_candidates.json` files**: mined words are only suggestions, and a reviewer moves the good ones into `packs/<lang>.json` by hand. Everything imported is `"verified": false`.

## Accuracy

```bash
python server/scripts/run_eval.py     # writes var/eval.json (not pushed); also runs in pytest
python server/scripts/run_eval.py --publish   # also writes data/eval/eval_report.json: commit it, so /eval works on a new deployment
```

Then open **[http://localhost:8000/eval](http://localhost:8000/eval)** for the four languages side by side. The first number is **false symptoms per 100 everyday sentences** (`everyday_*.jsonl`, must be 0). Then: complaints wrapped in filler words (`filler_*.jsonl`), recall on hand-written first-person sentences (`data/eval/{hi,hr,pa}_speech.jsonl`), recall on the spreadsheet rows, sentences with no symptom that must match nothing (`negatives.jsonl`), and the first 30 Haryanvi sentences against plain machine translation. `pytest` fails if recall drops below the thresholds in `server/tests/test_eval.py`.

> The sentences were written by an AI, not recorded from patients. A native speaker should replace them before the numbers mean anything.

---

## Environment variables

All optional. The app starts with no `.env` file at all (typing-only without a Sarvam key).

```bash
cp .env.example .env
# edit .env and add only the keys you want
```

| Variable | Default | Description |
|---|---|---|
| `SARVAM_API_KEY` | — | Turns on voice (speech-to-text and text-to-speech in Hindi, Haryanvi, Punjabi and Marathi) and translation. Sarvam is the only external service the app calls. Get a key at [sarvam.ai](https://www.sarvam.ai/) |
| `SARVAM_STT_MODEL` | `saaras:v4` | Sarvam speech-to-text model |
| `SARVAM_TTS_MODEL` | `bulbul:v3` | Sarvam text-to-speech model |
| `SARVAM_TTS_SPEAKER` | `shubh` | Sarvam TTS voice — `shubh` (male) or `ishita` (female) |
| `DEMO_DOCTOR` | `1` | Creates the demo doctor account (`demo@lakshansetu.in` / `demo1234`). Set `0` for a real deployment; with `APP_ENV=production` the server refuses to start while it is `1` |
| `DATABASE_URL` | `sqlite:///./var/db.sqlite3` | Database. Empty means the default. Any `postgresql+psycopg://user:password@host:5432/name?sslmode=require` works (`postgres://` and `postgresql://` are accepted too). For the local PostgreSQL service (`--profile localdb`), see `.env.example`. Older databases are upgraded on start |
| `DOCTOR_ALLOWED_EMAILS` | empty | Who may create a doctor account: full addresses and whole domains, comma-separated (`hospital.com, me@gmail.com`). Empty means open in development and closed in production |
| `CLIENT_IP_HEADER` | empty | Header holding the visitor's real address, for hosts that set it trustworthily (Vercel: `x-forwarded-for`). Only when every request passes through that host |
| `MAX_AUDIO_MB` | `5` | Largest voice recording (use `4` on Vercel, whose request limit is 4.5 MB) |
| `DB_POOL_SIZE`, `DB_MAX_OVERFLOW` | `3`, `2` | Database connections per app instance (serverless: `1`, `0`) |
| `SKIP_DB_INIT` | off | Skip table set-up at startup; run `python scripts/init_db.py` once per deploy instead |
| `MAX_NEW_VISITS_PER_HOUR` | `120` | Visits one address may start per hour (a clinic's kiosks usually share one address) |
| `FORWARDED_ALLOW_IPS` | `127.0.0.1` | Behind a reverse proxy: the proxy's address, so rate limits count the visitor (never `*`) |
| `APP_ENV` | `development` | `production` on the live server: `SECRET_KEY` becomes required and sign-up refuses to run without working email |
| `SECRET_KEY` | _(made once, saved in `var/secret_key`)_ | Signs the sign-up codes and the PDF download links. Required in production: `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_SECURITY`, `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_FROM` | empty (port 587, `starttls`) | Email for the doctor sign-up code. With `SMTP_HOST` empty, codes are printed in the server log (development only) |
| `POSTGRES_PASSWORD` | `lakshan` | Password of the Docker PostgreSQL service (not published to your machine; change it on a shared server) |

### With and without a key

| | No key (typing only) | `SARVAM_API_KEY` set |
|---|---|---|
| Patient input | Typed | Spoken (Sarvam `saaras:v4`, press to talk) or typed |
| Prompts | Shown on screen | Shown and read aloud (Sarvam `bulbul:v3`) in the patient's language |
| English gist of what the patient said | — | Added beside every line |
| Doctor's questions | Ready-made list, or typed in Hindi | Also typed or spoken in English, translated for the patient |
| Lexicon matching | ✅ same | ✅ same |

Haryanvi has no Sarvam language code, so Haryanvi patients are transcribed, spoken to and translated as Hindi.

---

## Development

```bash
# Backend (Python 3.12). Without Docker the app does not read .env itself: load it into the shell first.
cd server
pip install -e ".[dev]"
set -a; source ../.env; set +a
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

Creates four patients waiting for the doctor (one Hindi, one Haryanvi, one Punjabi, one Marathi) so the dashboard is not empty when you record the demo video on `/demo`. In Docker: `docker compose exec app python scripts/seed_demo.py`.

### Clear test data, close a visit, change database

- **Close a visit without a prescription:** on a patient's screen the doctor presses **Close visit** (twice, to confirm). The visit leaves the queue and the patient sees that the doctor has seen their message.
- **Security:** what was found and fixed, and what to set before going live, is in `docs/SECURITY_AUDIT.md`.
- **Clear all test visits:** `python server/scripts/clear_test_data.py` shows what would go; add `--yes` to delete. Doctor accounts stay. With SQLite it copies the database file first; in Docker use `docker compose exec app python scripts/clear_test_data.py --yes`.
- **Move from SQLite to the Docker PostgreSQL:** the Postgres database starts empty. To keep your doctor account: `docker compose exec app python scripts/import_doctors_from_sqlite.py var/db.sqlite3` (the `./var` folder is mounted into the container).
- **Run the tests on PostgreSQL** instead of in-memory SQLite: start a throwaway database, then `TEST_DATABASE_URL=<url> DATABASE_URL=<same url> pytest` (it drops and recreates the tables, so never point it at real data).

---

## Make the homepage yours

Everything editable lives in **`web/src/content/site.ts`**:

- `founders`: names, roles, two-line backgrounds, LinkedIn/GitHub links. Put photos in `web/public/founders/` (square JPG/PNG, at least 600 px) and set `photo` to e.g. `/founders/yash-sangwan.jpg`. Use a new file name when you replace a photo, so browsers do not show an old copy. Initials show until a photo exists.
- `demoYoutubeId`: after uploading the video, paste the id (the part after `v=`). The homepage embeds it.
- `repoUrl`: your public GitHub link for the footer.
- `heroExamples` and `stories`: the examples on the homepage, built from the lexicon.

---

## Safety note

**This app never diagnoses or prescribes.**

- Symptom matching comes entirely from `data/lexicon/*.json`. No AI, no network calls inside `server/app/pipeline/`. The app never asks the patient questions of its own.
- Lexicon entries not yet confirmed by a clinician are tagged **"unverified"** on the doctor's screen.
- The app does not rank patients by how serious they sound: the doctor's queue is first come, first served. Punjabi and Marathi text is marked `TODO verify` until a native reader checks it.
- The explain-back only repeats what the doctor wrote, in simple Hindi, Punjabi or Marathi from `data/rx/rx_templates.json`. The doctor sees the preview before sending.
- The doctor's ready-made questions and advice live in `data/consult/*.json`, with English, Hindi, Punjabi and Marathi text.
- Nothing in this app constitutes medical advice. It is a communication aid for a consult already in progress.

---

## Repo layout

```
lakshan-setu/
├── data/
│   ├── lexicon/          # concepts.json, packs/, modifiers/, dialect_hr.json
│   ├── source/           # spreadsheets and review files (not in the image)
│   ├── rx/               # rx_templates.json (prescription → Hindi, Punjabi and Marathi)
│   ├── consult/          # questions.json, advice.json (doctor → patient, bilingual)
│   └── eval/             # {hi,hr,pa}_speech, *_dataset, negatives, test_sentences (.jsonl)
├── server/
│   ├── app/
│   │   ├── pipeline/     # normalise → lexicon → extract → run → summary, consult, rx_*
│   │   ├── providers/    # sarvam.py (STT/TTS), translate.py (Sarvam Translate)
│   │   ├── languages.py  # hi / hr / pa → Sarvam language codes
│   │   ├── routers/      # auth, sessions, doctor, speech, rx, eval
│   │   ├── pdf.py        # bilingual prescription slip (fpdf2 + HarfBuzz)
│   │   └── assets/fonts/ # Mukta, Tiro Devanagari Hindi, Noto Sans Gurmukhi (SIL OFL)
│   └── scripts/          # translate_templates.py, run_eval.py, import_dataset.py, import_pa_dataset.py, seed_demo.py,
│                         # clear_test_data.py, import_doctors_from_sqlite.py, smoke_sarvam.py, check_homepage_examples.py
├── web/src/
│   ├── content/site.ts   # homepage text, founders, demo video id
│   ├── i18n/             # patient strings: hi.ts, pa.ts, useT()
│   ├── pages/            # Home, patient/*, doctor/*, Demo, Eval
│   ├── components/       # patient/*, doctor/* (AskPanel, PrescribePanel), …
│   └── lib/voice/        # wavRecorder, stt, speak, useVoice, useDictation, useSpeaker (all Sarvam via /api)
├── var/                  # eval results, and the SQLite DB when running without Docker (git-ignored)
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

---

## Out of scope

Diagnosis or prescribing by the app, patient accounts (patients sign in with name and age only), ABHA / hospital-record integration, a native mobile app, and languages beyond Hindi, Haryanvi and Punjabi. All listed in the pitch deck.

---

## License

MIT © 2026 Yash Sangwan
