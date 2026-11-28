# Lakshan Setu — Round 2 build plan

Nov 28, 2026 · @Yash Sangwan

Build one flow that works end to end by Nov 30, 2026, 11:59 pm IST: a patient speaks their symptoms in Haryanvi or Hindi, the app asks one follow-up and flags danger signs, and the doctor gets a one-screen English history with the patient's own words beside each symptom.

## Scope

P0 is the patient-to-doctor flow, and it must work with no API keys. Build nothing from P1 until every P0 item works end to end in `docker compose up`.

The rule behind every feature: **the app never diagnoses or prescribes. The doctor decides; the app listens and explains.**

### P0: must work in the video and on a fresh machine

1. **Patient speaks.** Tap the mic, speak in Hindi or Haryanvi, and see the words appear live in large Devanagari.
2. **Dialect phrases become English symptoms.** Phrases from the lexicon are highlighted and mapped to English symptoms, keeping the patient's exact words.
3. **One follow-up for unclear phrases.** When a phrase can mean more than one thing, the app asks one question aloud. The patient answers by voice or taps a big option. At most 2 follow-ups per patient.
4. **Danger signs raise an instant alert** on both the patient and doctor screens, and the patient moves to the top of the queue.
5. **Medicine requests get a gentle reply.** "Kimein dawa bata do" gets a spoken answer that the doctor will decide.
6. **The doctor sees a one-screen English history:** a queue sorted by urgency, red flags first, a symptom table with the patient's words beside each English term, and any phrases the app didn't understand, kept word for word.
7. **A demo view** shows the patient and doctor screens side by side, for the video.
8. **It runs with `docker compose up` and no keys**, using the browser's speech recognition and voice plus the built-in lexicon.

### P1: add only after P0 works

- **Explain-back:** the doctor dictates the prescription in English, the app writes a simple Hindi explanation, the doctor approves it, and only then does the patient hear it.
- **Sarvam mode:** with a `SARVAM_API_KEY`, better Hindi speech recognition, a natural Hindi voice, and an English gist of phrases the lexicon missed.
- **Evaluation page:** your test sentences, the lexicon's accuracy, and what plain translation got wrong. This is your evidence slide.

### Out of scope (say so in the deck)

Diagnosis or prescribing, logins and accounts, ABHA or hospital-record integration, a native mobile app, and languages beyond Hindi and Haryanvi.

## Pipeline

&#91;embedded content: End-to-end pipeline · P0 patient flow on top, P1 explain-back below\]

Speech is the only input on both sides: the patient talks before the consult, and the doctor talks after it. The lexicon in the middle is the only part that decides what a phrase means, so the app behaves the same with or without API keys.

## Screens and features

It's one web app that runs in Chrome or Edge on a laptop or desktop: no mobile app and nothing to install. Five routes. The patient kiosk is built for someone who can't read: one action at a time, and everything is spoken aloud as well as shown.

| Route | Who uses it | Priority |
| --- | --- | --- |
| `/` | Anyone: two big cards, "Patient" and "Doctor", plus a badge showing Free mode or Sarvam mode | P0 |
| `/patient` | Patient, at a laptop or desktop browser in the waiting area (the layout still works on a tablet) | P0 |
| `/doctor` and `/doctor/:sessionId` | Doctor, on a laptop | P0 |
| `/demo` | You, recording the video: patient and doctor side by side | P0 |
| `/eval` | Judges: test sentences and accuracy | P1 |

### Patient kiosk (`/patient`)

1. **Welcome.** The screen shows a large mic button and says aloud: "नमस्ते! माइक दबाइए और अपनी तकलीफ़ बोलिए।" Name and age are optional: the patient can say "रामेश, 54 साल" or skip.
2. **Listening.** The mic pulses. The live transcript appears in 32 px Devanagari. As each lexicon phrase is recognised, it glows and a small chip appears under the transcript, such as "जी उचटता → loss of appetite?". The English on the chip is for the demo; the patient doesn't need it.
3. **Follow-up.** An amber card appears, the question is spoken, and 2–3 big buttons with icons show the options, for example: "कमरा घूमता है" / "आँखों के आगे अंधेरा". The patient can tap or just speak the answer.
4. **Danger sign.** The whole screen turns red and says: "तुरंत डॉक्टर को दिखाइए, यह ज़रूरी है।" A "Staff alerted" badge shows that the doctor's screen has the alert too.
5. **Medicine request.** A soft blue card says: "दवा डॉक्टर साहब ही बताएंगे। आप अपनी तकलीफ़ बताते रहिए।"
6. **Done.** The patient says "बस" or "हो गया", or taps Done. The screen shows a big token number and says: "आपकी बात डॉक्टर साहब तक पहुँच गई है।" It resets for the next patient after 20 seconds.

Always visible: "फिर से बोलिए" (speak again) and a small keyboard icon that opens a text box, for when the mic is blocked or the browser doesn't support speech.

### Doctor dashboard (`/doctor`, `/doctor/:sessionId`)

- **Queue (left rail):** patient cards sorted red, then amber, then green, then by arrival. Each card shows name, age and sex, the chief complaint in English, minutes waiting, and a red-flag badge. It refreshes every 2 seconds.
- **History (main panel), top to bottom:**
  1. A red-flag banner, if any, with the exact words that triggered it.
  2. The chief complaint and its duration in one line, such as "Dizziness with blackouts, on and off for 2 weeks".
  3. A symptom table: English symptom, the patient's words in Devanagari, duration, pattern (constant or on and off), and the follow-up answer.
  4. "Not understood": every phrase the lexicon missed, word for word, so nothing is lost. In Sarvam mode, an English gist sits beside each one.
  5. A note if the patient asked for medicine.
  6. The full transcript with timestamps, collapsed by default.
  7. A footer: "Generated from the patient's own speech. No diagnosis has been made."
- **Actions:** mark seen, edit a symptom inline, and start explain-back (P1).
- **Unverified meanings:** a lexicon meaning your mausi hasn't confirmed yet shows a small "unverified" tag.

### Explain-back (P1, right panel of `/doctor/:sessionId`)

1. The doctor taps the mic and dictates in English: "Paracetamol 500, one tablet three times a day after food for 3 days. Come back if the fever lasts more than 3 days."
2. The app splits it into medicine, dose, how often, before or after food, and for how many days, in a table the doctor can edit.
3. The app writes simple Hindi from templates: "पैरासिटामॉल की एक गोली, दिन में तीन बार, खाना खाने के बाद, तीन दिन तक।"
4. The doctor presses Approve. Only then does the patient screen speak it and show a picture card, with sun and moon icons for morning and night doses.

### Demo view (`/demo`)

One browser window split in two: the patient kiosk on the left half and the doctor's history on the right, both live. Record the whole video on this screen.

### Evaluation page (`/eval`, P1)

Accuracy at the top: "Lakshan Setu: 27/30 symptoms right; plain translation: 11/30" (your real numbers). Below that, one row per test sentence: the sentence, the expected symptom, what Lakshan Setu found, what plain translation gave, and a tick or cross.

## UI design system

It should feel like a calm clinic, not a startup dashboard: an off-white page, one deep teal for actions, and colour used only for meaning. Design for a 1366 × 768 laptop screen first. Both screens must also hold up at 1920 × 1080 and on a tablet.

| Token | Value | Used for |
| --- | --- | --- |
| Primary | Teal `#0F766E` | Mic button, main actions, links |
| Page | Off-white `#FAFAF7`, cards white | Backgrounds |
| Ink | Slate `#0F172A`, muted `#475569` | Text |
| Danger | Red `#DC2626` on `#FEF2F2` | Red flags only |
| Follow-up | Amber `#D97706` on `#FFFBEB` | Follow-up questions, unverified tags |
| Done | Green `#059669` | Seen, approved, token screen |
| Patient's words | Teal-tinted quote, left border `#99F6E4` | Every Devanagari quote on the doctor's screen |

**Type:** Noto Sans Devanagari for all Hindi (patient transcript 32 px, buttons 24 px), Inter for English (14–16 px on the doctor screen). Line height 1.5. Load both from Google Fonts.

**Components:** shadcn/ui (Button, Card, Badge, Table, Dialog, Tabs, Tooltip, Sonner for toasts), lucide-react icons, and Framer Motion for the mic pulse and for chips sliding in.

### Patient kiosk layout

- A centred column, at most 760 px wide, with the mic button (128 px circle) in the middle of the screen and the transcript above it.
- One main action at a time. Every button is at least 64 px tall with an icon beside the words.
- Every prompt is both spoken and shown. Nothing requires reading English.
- The whole kiosk works with the keyboard too: Space starts and stops the mic, and 1/2/3 pick follow-up options. This helps you record the demo smoothly.

### Doctor dashboard layout

- Three columns on a laptop: queue (280 px), history (fluid), explain-back (360 px, P1). On narrow screens, explain-back moves under the history.
- Dense but scannable: 14 px tables, English labels, and the patient's own words always in the teal quote style.
- J and K move to the next and previous patient.

### States to design for both screens

Idle, listening, processing, follow-up, red flag, done, and errors: mic permission denied, browser without speech support (show "Chrome या Edge में खोलिए" and the text box), and server unreachable.

### Accessibility

Text contrast at least 4.5:1. The live transcript sits in an `aria-live="polite"` region. Respect `prefers-reduced-motion` by turning off the mic pulse. Red-flag alerts use words and an icon, never colour alone.

## Architecture and tech stack

One container: a FastAPI server serves both the API and the built React web app at `http://localhost:8000`. `docker compose up` starts that one service, with a volume for the SQLite database. One service is the easiest thing to run, deploy and debug in three days.

The lexicon and red-flag rules sit at the centre in both modes. They are your differentiator, and they keep the app's behaviour predictable and safe. Speech providers are swappable around them.

|  | Free mode (default, no keys) | Sarvam mode (`SARVAM_API_KEY` set) |
| --- | --- | --- |
| Speech to text | Browser Web Speech API, `hi-IN`, live words as you speak | Sarvam speech-to-text: press to talk, transcript about a second after you stop |
| Text to speech | Browser `speechSynthesis` with a Hindi voice | Sarvam text-to-speech, a natural Hindi voice |
| Understanding | Lexicon + rules | Same lexicon + rules, plus an English gist of phrases the lexicon missed |
| Doctor summary | Built from templates | Same templates |

The app picks the mode at startup. `GET /api/config` tells the web app which mode it's in, and the home page shows a badge.

### Free mode details

- The Web Speech API works in Chrome and Edge, not Firefox. It needs an internet connection and runs only on `localhost` or HTTPS, which also matters for the live link.
- Set `recognition.lang = 'hi-IN'`, `interimResults = true` and `continuous = true`. Send only final results to the server; show interim words greyed out.
- For speaking, pick the first voice whose `lang` starts with `hi`. If there is none, show the text and a note instead of failing.

### Sarvam mode details

- **Speech to text:** `POST https://api.sarvam.ai/speech-to-text`, multipart form, with the key in an `api-subscription-key` header ([Sarvam docs](https://docs.sarvam.ai/api-reference-docs/api-guides-tutorials/speech-to-text/rest-api.md)). The REST endpoint is for clips under 30 seconds, so record one answer at a time ([overview](https://docs.sarvam.ai/api-reference-docs/api-guides-tutorials/speech-to-text/overview.md)).
- Call it twice per clip: `mode=transcribe` with `language_code=hi-IN` to keep the patient's words, and `mode=translate` for the English gist.
- Sarvam's default model has changed recently: the June 2026 changelog made `saaras:v3` the default ([changelog](https://docs.sarvam.ai/changelog/2026/6/29.md)), and newer docs recommend `saaras:v4`. Put the model name in an env variable and check the docs on the day.
- Record audio in the browser as 16 kHz mono WAV, not WebM, to avoid format problems.
- **Text to speech:** `POST https://api.sarvam.ai/text-to-speech` with JSON. The audio comes back base64-encoded in an `audios` list ([TTS docs](https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/rest-api/llms.txt)). Hindi examples use `bulbul:v3` with speakers such as `shubh` or `ishita` ([voices](https://docs.sarvam.ai/api-reference-docs/api-guides-tutorials/text-to-speech/voices)). Keep the model and speaker in env variables too.
- **Never call Sarvam from the browser.** The key stays on the server, and the web app calls `/api/stt` and `/api/tts`.
- Give Copilot Sarvam's full docs as one file: [docs.sarvam.ai/llms-full.txt](https://docs.sarvam.ai/llms-full.txt).

### Stack

| Layer | Choice | Why |
| --- | --- | --- |
| Backend | Python 3.12, FastAPI, Pydantic v2, SQLModel on SQLite, `rapidfuzz`, `httpx`, `pytest` | Fast to write; fuzzy matching handles spelling variation |
| Web app | React + TypeScript + Vite, Tailwind CSS, shadcn/ui, TanStack Query, React Router, Framer Motion, lucide-react | Polished UI quickly; Copilot knows it well |
| Live updates | The doctor screen polls every 2 seconds | Simple and reliable; switch to server-sent events only if there's time |
| Container | Multi-stage Dockerfile: build the web app with Node, copy it into the Python image | One image, one port |
| Optional LLM | Any OpenAI-compatible endpoint via `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` | Only to polish the English summary; never used to find symptoms or red flags |

## Repo structure

Create the repo as `lakshan-setu` and paste this tree into Copilot as the target layout. The lexicon and rules live in `data/` as JSON, so your mausi's corrections never need a code change.

```text
lakshan-setu/
├── README.md                      # what it is, 1-command run, env vars, screenshots, demo link
├── LICENSE                        # MIT
├── docker-compose.yml             # one service "app", port 8000, volume for ./var
├── Dockerfile                     # stage 1: build web/ with Node; stage 2: Python image serving API + web/dist
├── .env.example                   # every env var, all optional, with comments
├── .github/
│   └── copilot-instructions.md    # rules Copilot follows on every request (see "Building with Copilot")
├── docs/
│   ├── PLAN.md                    # this document, exported as Markdown
│   ├── architecture.png           # the pipeline diagram, for the README and deck
│   └── demo-script.md             # the 3-minute video script
├── data/
│   ├── lexicon/
│   │   ├── symptoms.json          # canonical English symptoms: code, label, body system
│   │   ├── phrases.json           # Haryanvi/Hindi phrases -> symptom codes, follow-ups, verified flag
│   │   ├── dialect_normalise.json # Haryanvi word forms -> standard Hindi (कदे -> कभी, से -> है)
│   │   └── red_flags.json         # danger-sign rules and the alert text
│   ├── rx/
│   │   └── hindi_templates.json   # dose, frequency, timing, duration -> simple Hindi (P1)
│   └── eval/
│       └── test_sentences.jsonl   # your recorded sentences + expected symptoms + plain-translation output
├── server/
│   ├── pyproject.toml
│   ├── app/
│   │   ├── main.py                # FastAPI app, mounts /api routers and serves web/dist at /
│   │   ├── config.py              # reads env vars, decides free vs Sarvam mode
│   │   ├── db.py                  # SQLite engine and session (file in ./var)
│   │   ├── models.py              # Session, Utterance, Finding, Alert, FollowUp, Prescription
│   │   ├── schemas.py             # request and response models for the API
│   │   ├── routers/
│   │   │   ├── config.py          # GET /api/config, GET /api/health
│   │   │   ├── sessions.py        # create session, add utterance, answer follow-up, finish
│   │   │   ├── doctor.py          # queue, history, mark seen, edit finding
│   │   │   ├── speech.py          # POST /api/stt, POST /api/tts (Sarvam mode only)
│   │   │   ├── rx.py              # parse, edit, approve prescription (P1)
│   │   │   └── eval.py            # GET /api/eval results (P1)
│   │   ├── pipeline/
│   │   │   ├── normalise.py       # Unicode clean-up, Haryanvi -> standard Hindi, Roman variants
│   │   │   ├── lexicon.py         # loads data/lexicon, fuzzy-matches phrases, returns spans
│   │   │   ├── extract.py         # duration, how often, severity, body side
│   │   │   ├── followup.py        # picks the next question, resolves answers to a meaning
│   │   │   ├── red_flags.py       # evaluates rules after every utterance and answer
│   │   │   ├── intents.py         # medicine request, "done", "repeat"
│   │   │   ├── summary.py         # builds the doctor's English history
│   │   │   ├── rx_parse.py        # English dictation -> medicine rows (P1)
│   │   │   ├── rx_explain.py      # medicine rows -> simple Hindi (P1)
│   │   │   └── run.py             # one function: process_utterance(session, text) -> result
│   │   └── providers/
│   │       ├── sarvam.py          # speech-to-text and text-to-speech calls
│   │       └── llm.py             # optional OpenAI-compatible summary polish
│   ├── scripts/
│   │   ├── seed_demo.py           # creates 3 demo patients (one red flag) for the doctor queue
│   │   └── run_eval.py            # scores data/eval/test_sentences.jsonl, writes var/eval.json
│   └── tests/
│       ├── test_lexicon.py        # every phrase in phrases.json matches its own variants
│       ├── test_red_flags.py      # chest pain + sweating alerts; chest pain alone asks a follow-up
│       ├── test_extract.py        # "दो हफ़्ते से" -> 2 weeks, "कदे" -> on and off
│       └── test_api.py            # full patient flow through the API with no keys
└── web/
    ├── package.json
    ├── vite.config.ts             # proxies /api to :8000 in development
    ├── index.html                 # loads Noto Sans Devanagari and Inter
    └── src/
        ├── main.tsx
        ├── App.tsx                # routes: /, /patient, /doctor, /doctor/:id, /demo, /eval
        ├── lib/
        │   ├── api.ts             # typed fetch helpers for every endpoint
        │   ├── types.ts           # mirrors server/app/schemas.py
        │   └── voice/
        │       ├── browserStt.ts  # Web Speech API wrapper: start, stop, interim and final events
        │       ├── wavRecorder.ts # 16 kHz mono WAV recording for Sarvam mode
        │       ├── speak.ts       # browser voice or /api/tts audio, one function
        │       └── useVoice.ts    # React hook that picks the right mode from /api/config
        ├── pages/
        │   ├── Home.tsx
        │   ├── PatientKiosk.tsx
        │   ├── DoctorQueue.tsx
        │   ├── DoctorPatient.tsx
        │   ├── Demo.tsx           # PatientKiosk + DoctorPatient side by side
        │   └── Eval.tsx
        └── components/
            ├── MicButton.tsx      # 128 px, pulse while listening, Space to toggle
            ├── LiveTranscript.tsx # interim words grey, matched phrases highlighted
            ├── PhraseChip.tsx     # "जी उचटता → loss of appetite?"
            ├── FollowUpCard.tsx   # spoken question + big options, 1/2/3 keys
            ├── RedFlagBanner.tsx
            ├── MedicineNotice.tsx
            ├── TokenScreen.tsx
            ├── QueueCard.tsx
            ├── SymptomTable.tsx   # English symptom | patient's words | duration | pattern | answer
            ├── PatientQuote.tsx   # teal quote style for Devanagari
            ├── TranscriptPanel.tsx
            ├── RxPanel.tsx        # P1
            └── ModeBadge.tsx      # "Free mode" / "Sarvam mode"
```

## Data formats

The lexicon is the product. Start with about 30 phrases from your mausi's patients, mark each one `verified: false` until she confirms it, and grow it from there.

### `data/lexicon/phrases.json`: one entry per phrase

```json
{
  "id": "jee_uchatna",
  "variants": ["जी उचटना", "जी उचटता", "जी उचट रया", "खान में जी ना करता", "jee uchatna", "ji uchat"],
  "dialect": "haryanvi",
  "meanings": [
    { "code": "loss_of_appetite", "answer_keywords": ["भूख", "खाना", "खान", "bhookh"] },
    { "code": "nausea",           "answer_keywords": ["उल्टी", "मिचला", "ulti"] },
    { "code": "low_mood",         "answer_keywords": ["मन", "उदास", "अकेला"] }
  ],
  "follow_up": {
    "question_hi": "जी उचटने से आपका मतलब क्या है: भूख नहीं लगती, उल्टी जैसा लगता है, या मन उदास रहता है?",
    "options": [
      { "code": "loss_of_appetite", "label_hi": "भूख नहीं लगती", "icon": "utensils" },
      { "code": "nausea",           "label_hi": "उल्टी जैसा",      "icon": "frown" },
      { "code": "low_mood",         "label_hi": "मन उदास",        "icon": "cloud-rain" }
    ]
  },
  "verified": false,
  "source": "Mausi, OPD patient phrase"
}
```

A phrase with one meaning has a single item in `meanings` and no `follow_up`.

### Seed phrases to confirm with your mausi

These are starting guesses. She should correct the meanings and add the variants patients actually use.

| Phrase (as patients say it) | Candidate meaning(s) | Follow-up question |
| --- | --- | --- |
| जी उचटता / ना खान में जी करता | Loss of appetite, nausea or low mood | Yes |
| माथा भन्नाना | Headache or dizziness | Yes |
| चक्कर आना / सिर घूमना | Vertigo or near-fainting | Yes: "कमरा घूमता है, या आँखों के आगे अंधेरा आता है?" |
| आखा के आगे अंधेरा छा जावे | Near-fainting (blackouts) | No |
| जी घबराना | Palpitations, anxiety or nausea | Yes |
| सीने में गैस का दर्द / छाती में दर्द | Chest pain | Yes: "पसीना आता है? साँस फूलती है? दर्द बाएँ हाथ में जाता है?" |
| पेट में जकड़न / ऐंठन / मरोड़ | Abdominal cramps | No |
| बदन टूटना / हाथ-पैर टूटना | Body aches | No |
| ताप / बुखार | Fever | No |
| साँस फूलना / साँस चढ़ना | Breathlessness | No |
| बेहोश हो गया / गश आना | Fainting | No (red flag) |
| मुँह टेढ़ा / एक तरफ़ का हाथ सुन्न | One-sided weakness or face droop | No (red flag) |

Word forms for `dialect_normalise.json`, also to confirm: कदे → कभी, किमें → कुछ, होवे है → होता है, से (as a verb) → है, आखा → आँखें, तै / ते → से, घणा → बहुत. Keep every original word for the doctor's screen; normalise only a copy for matching.

### `data/lexicon/red_flags.json`

```json
{
  "id": "chest_pain_with_sweat_or_breath",
  "all_of": ["chest_pain"],
  "any_of": ["sweating", "breathlessness", "pain_to_left_arm_or_jaw"],
  "level": "red",
  "alert_en": "Chest pain with sweating or breathlessness. See immediately.",
  "alert_hi": "तुरंत डॉक्टर को दिखाइए, यह ज़रूरी है।",
  "verified": false
}
```

Starting rules for your mausi to confirm: chest pain with sweating, breathlessness or arm/jaw pain; fainting; one-sided weakness, face droop or slurred speech; breathlessness at rest; vomiting blood or blood in stool; bleeding or severe stomach pain in pregnancy; a fit (seizure); high fever with a stiff neck or confusion; thoughts of self-harm. Chest pain alone sets the patient to amber and triggers the chest-pain follow-up; the answer decides red.

### Database (SQLite via SQLModel)

| Table | Key fields |
| --- | --- |
| `Session` | `id`, `token_no`, `name`, `age`, `sex`, `created_at`, `status` (intake, follow\_up, ready, seen), `triage` (green, amber, red), `asked_for_medicine` |
| `Utterance` | `id`, `session_id`, `text_original`, `text_normalised`, `source` (browser, sarvam, typed), `english_gist`, `created_at` |
| `Finding` | `id`, `session_id`, `phrase_id`, `symptom_code`, `label_en`, `patient_words`, `span_start`, `span_end`, `duration`, `pattern`, `status` (confirmed, needs\_follow\_up, resolved), `verified` |
| `FollowUp` | `id`, `session_id`, `finding_id`, `question_hi`, `options_json`, `answer_text`, `answer_code`, `asked_at`, `answered_at` |
| `Alert` | `id`, `session_id`, `rule_id`, `level`, `alert_en`, `trigger_words`, `created_at` |
| `Prescription` (P1) | `id`, `session_id`, `dictation_en`, `items_json`, `explanation_hi`, `approved_at` |

## API contract

Every endpoint lives under `/api`, takes and returns JSON (except audio), and works with no keys unless marked Sarvam. Speech is turned into text in the browser in free mode, so the core endpoint just takes text.

| Method and path | Request | Response |
| --- | --- | --- |
| `GET /api/health` | none | `{ "ok": true }` |
| `GET /api/config` | none | `{ "mode": "free" or "sarvam", "tts": "browser" or "sarvam", "llm": false, "lexicon_size": 32 }` |
| `POST /api/sessions` | `{ "name"?, "age"?, "sex"? }` | `{ "id", "token_no" }` |
| `POST /api/sessions/{id}/utterances` | `{ "text", "source": "browser" or "sarvam" or "typed", "english_gist"? }` | `TurnResult` (below) |
| `POST /api/sessions/{id}/follow-ups/{fid}` | `{ "text"? , "code"? }`: spoken answer or tapped option | `TurnResult` |
| `POST /api/sessions/{id}/finish` | none | `{ "token_no", "say_hi" }` |
| `GET /api/doctor/queue` | none | list of `{ id, token_no, name, age, sex, triage, chief_complaint_en, waiting_min, alerts }`, red first |
| `GET /api/doctor/sessions/{id}` | none | `History` (below) |
| `PATCH /api/doctor/findings/{fid}` | `{ "label_en"?, "duration"?, "status"? }` | updated finding |
| `POST /api/doctor/sessions/{id}/seen` | none | `{ "ok": true }` |
| `POST /api/stt` (Sarvam) | multipart `file` (WAV) | `{ "text", "english_gist" }`; `501` in free mode |
| `POST /api/tts` (Sarvam) | `{ "text", "lang": "hi-IN" }` | `audio/wav`; `501` in free mode |
| `POST /api/sessions/{id}/rx` (P1) | `{ "dictation_en" }` | `{ "items": [...], "explanation_hi" }` |
| `POST /api/sessions/{id}/rx/approve` (P1) | `{ "items", "explanation_hi" }` (edited) | `{ "approved_at" }` |
| `GET /api/sessions/{id}/rx` (P1) | none | approved explanation, polled by the patient screen |
| `GET /api/eval` (P1) | none | contents of `var/eval.json` |

### `TurnResult`: what the patient screen acts on after every utterance

```json
{
  "matches": [
    { "phrase_id": "jee_uchatna", "patient_words": "जी उचटता पड़ा है", "span": [12, 30],
      "label_en": "Loss of appetite?", "needs_follow_up": true, "verified": false }
  ],
  "follow_up": { "id": 7, "question_hi": "…", "options": [ { "code": "loss_of_appetite", "label_hi": "भूख नहीं लगती", "icon": "utensils" } ] },
  "alert": null,
  "medicine_request": false,
  "say_hi": "ठीक है। एक बात बताइए…",
  "triage": "amber"
}
```

`say_hi` is the one sentence the kiosk speaks next. Priority when several things happen in one turn: alert first, then medicine reply, then follow-up, then a short acknowledgement.

### `History`: what the doctor screen shows

```json
{
  "session": { "id": 3, "token_no": 12, "name": "रामेश", "age": 54, "sex": "M", "triage": "red" },
  "alerts": [ { "level": "red", "alert_en": "Chest pain with sweating…", "trigger_words": "सीने में गैस का दर्द … पसीना" } ],
  "chief_complaint_en": "Chest pain with sweating, since this morning",
  "findings": [ { "label_en": "Chest pain", "patient_words": "सीने में गैस का दर्द", "duration": "since this morning",
                   "pattern": "constant", "follow_up_answer": "हाँ, पसीना आता है", "verified": false } ],
  "not_understood": [ { "text": "…", "english_gist": null } ],
  "asked_for_medicine": true,
  "transcript": [ { "at": "10:42", "text": "…", "source": "browser" } ]
}
```

## Pipeline logic

`pipeline/run.py` exposes one function, `process_utterance(session, text)`, which runs these steps in order and returns a `TurnResult`. Every step is plain Python with no network calls, so the whole pipeline is unit-tested and runs offline.

1. **Normalise (`normalise.py`).** Unicode NFC, drop punctuation, unify nukta and chandrabindu variants (ज़/ज, ँ/ं), and lower-case Roman text. Then make a matching copy with Haryanvi word forms swapped for standard Hindi from `dialect_normalise.json`. Keep a character map back to the original, so highlights land on the patient's real words.
2. **Match phrases (`lexicon.py`).** For every variant, slide a window of the same word count over the text and score it with `rapidfuzz.fuzz.ratio`. Accept at 85 or above. Take the longest match first and don't let matches overlap. Return the phrase id, the original words and the span.
3. **Extract details (`extract.py`)**, from the words near each match:
   - Duration: "(number) (दिन/हफ़्ते/महीने/साल) से", plus कल से, परसों से, आज सुबह से. Turn Hindi number words (एक–दस, डेढ़, ढाई) into digits, and output English ("2 weeks").
   - Pattern: कदे / कभी-कभी → on and off; हमेशा / लगातार → constant.
   - Severity: बहुत / घणा / तेज़ → severe.
   - Side: बाएँ / दाएँ → left / right.
4. **Detect intents (`intents.py`).** Medicine request: "दवा बता", "दवाई दे", "गोली दे", "इंजेक्शन", "कोई ऐसी दवा". Finish: "बस", "हो गया", "इतना ही". Repeat: "फिर से बोलो", "समझ नहीं आया".
5. **Check red flags (`red_flags.py`).** After every utterance and every follow-up answer, collect all confirmed symptom codes for the session and test each rule: every code in `all_of` and at least one in `any_of`. Raise each rule only once per session. A red rule sets triage to red; an unanswered chest-pain follow-up keeps it amber.
6. **Choose a follow-up (`followup.py`).** If a finding has several meanings, ask its question. Red-flag-related questions go first. Ask at most 2 per session, never two in a row about the same phrase, and skip if the patient's own words already settle it. Resolve a spoken answer by counting `answer_keywords` hits per meaning; on a tie or no hit, keep the card on screen so the patient can tap.
7. **Write the reply (`run.py`).** Pick `say_hi` by priority: alert, then medicine reply, then follow-up question, then a short acknowledgement such as "ठीक है, और कुछ?"
8. **Build the doctor's history (`summary.py`).** Chief complaint = the first red-flag finding, else the first finding, with its duration. One row per finding. Any stretch of 3 or more words that no phrase matched goes into "not understood", word for word. The optional LLM may only rewrite the chief-complaint sentence, and must be given the findings, not the transcript.
9. **Explain the prescription (P1, `rx_parse.py` and `rx_explain.py`).** Split the dictation into sentences. In each, find a medicine name (a small list of 50 common ones plus "any capitalised word before a strength"), strength ("500", "500 mg"), how often (once, twice, three times a day, OD, BD, TDS, at night), before or after food, and "for N days". Fill `hindi_templates.json`: twice a day → "दिन में दो बार, सुबह और रात", after food → "खाना खाने के बाद". Any line it can't parse is shown to the doctor in red and never spoken until she edits it.

**The evaluation script** (`scripts/run_eval.py`) runs every sentence in `test_sentences.jsonl` through steps 1–2, compares the symptom codes with the expected ones, and writes accuracy and a per-sentence table to `var/eval.json` for the `/eval` page.

## Building with Copilot

Give Copilot the plan once, then build in small steps and check each one before moving on. Use Copilot Chat in Agent mode in VS Code.

**Setup:** export this doc as Markdown, save it as `docs/PLAN.md` in the empty repo, and create `.github/copilot-instructions.md` with the text below. Copilot reads that file on every request.

```markdown
# Lakshan Setu — rules for Copilot

Lakshan Setu is a voice-first web app (not a mobile app). Patients speak symptoms in Hindi or
Haryanvi; the doctor gets a one-screen English history. Full spec: docs/PLAN.md.

## Never break these
- The app never diagnoses or prescribes. No code may suggest a disease or a medicine to a patient.
- The app must start with `docker compose up` and NO environment variables. Sarvam and LLM are optional.
- Symptom matching, follow-ups and red flags come only from data/lexicon/*.json and server/app/pipeline.
  No network calls and no LLM inside server/app/pipeline.
- API keys stay on the server. The browser never calls Sarvam directly.
- Keep the patient's original words everywhere; normalise only a copy for matching.

## Code style
- Python 3.12, FastAPI, SQLModel, type hints everywhere, pytest for every pipeline module.
- React + TypeScript (strict) + Vite + Tailwind + shadcn/ui. Types in web/src/lib/types.ts mirror server/app/schemas.py.
- Hindi UI text in Devanagari with Noto Sans Devanagari; English UI in Inter.
- Colours: primary #0F766E, page #FAFAF7, danger #DC2626, follow-up #D97706, done #059669.
- Patient screen: one main action at a time, buttons at least 64 px tall, every prompt spoken and shown.
- Small, working steps. After each step, list the command that proves it works.
```

**Prompts to run, in order.** Don't start the next one until the check passes.

| # | Prompt to give Copilot | Check before moving on |
| --- | --- | --- |
| 1 | "Read docs/PLAN.md. Create the skeleton from 'Repo structure': FastAPI server with `/api/health`, Vite React TS web app with Tailwind and shadcn/ui, multi-stage Dockerfile, docker-compose.yml (one service, port 8000, ./var volume), .env.example. Server serves web/dist at /. No features yet." | `docker compose up --build`, then `localhost:8000` shows the home page and `/api/health` returns ok |
| 2 | "Create the data/lexicon files using the schemas in 'Data formats', with the 12 seed phrases, the red-flag rules and the dialect word forms. Add symptoms.json with every code used." | `python -m json.tool` passes on each file |
| 3 | "Implement pipeline steps 1–3 (normalise, lexicon, extract) from 'Pipeline logic' with pytest tests." | Test passes: "कदे माथा भन्ना आवे से" finds the phrase, pattern on and off |
| 4 | "Implement steps 4–8 and run.py with tests, including chest pain with sweating raising a red alert." | `pytest` all green |
| 5 | "Implement models.py, db.py and every P0 endpoint in 'API contract'. Add test\_api.py that runs a full patient flow with no env vars." | `pytest` green; `/docs` lists the endpoints |
| 6 | "Build web/src/lib/voice: browserStt.ts (hi-IN, interim and final), speak.ts (Hindi browser voice), useVoice.ts reading /api/config, and ModeBadge." | Speak in Chrome and see words appear on a test page |
| 7 | "Build the patient kiosk from 'Screens and features' and 'UI design system', with all states including the typed fallback." | Full patient flow by voice, follow-up answered by voice |
| 8 | "Build the doctor queue and history screens. Poll every 2 seconds." | A red-flag patient jumps to the top within 2 seconds |
| 9 | "Build /demo (patient left, doctor right) and scripts/seed\_demo.py with 3 patients, one red." | Record a 30-second test video |
| 10 | P1: "Add Sarvam mode: providers/sarvam.py, /api/stt and /api/tts, wavRecorder.ts. Models and speaker from env. Read https://docs.sarvam.ai/llms-full.txt first." | With a key: better transcript; without: still free mode |
| 11 | P1: "Add explain-back: rx\_parse.py, rx\_explain.py, RxPanel, approve flow, patient screen speaks it after approval." | The paracetamol example produces correct Hindi |
| 12 | P1: "Add scripts/run\_eval.py and the /eval page." | Accuracy shows for your real test sentences |
| 13 | "Write README.md: one-command run, env vars table, screenshots, architecture image, demo video link, safety note." | A friend can run it from the README alone |

If Copilot gets stuck or a step grows too big, paste the error and the relevant section of this plan, and ask it to fix only that.

## Timeline

Freeze P0 by Sunday 6 pm and submit on Monday by 8 pm, not at 11:59. One of you owns the server and the lexicon, the other owns the web app; the prompt numbers refer to the Copilot table above. Swap the roles if your teammate is stronger on the server side.

### Saturday Nov 28, 2026

- [ ] Both: create the repo, add `docs/PLAN.md` and `.github/copilot-instructions.md`, run prompt 1 together (by 1 pm)
- [ ] You: prompts 2–5, so the data, pipeline and API work with tests
- [ ] You: call your mausi to confirm the 12 seed phrases, add 20 more, and give you 30 test sentences the way patients say them
- [ ] Teammate: prompts 6–7 (voice and patient kiosk), using made-up API responses until prompt 5 is ready

### Sunday Nov 29, 2026

- [ ] Teammate: prompts 8–9 (doctor screens, demo view, seed data), then every error and empty state
- [ ] You: load your mausi's lexicon, write `test_sentences.jsonl`, and run the same sentences through Google Translate for the comparison column
- [ ] You: prompt 12 (evaluation page); prompt 10 (Sarvam mode) only if you have a key
- [ ] Both, 6 pm: P0 freeze. The full flow works from `docker compose up` on both laptops
- [ ] Both, evening: prompt 11 (explain-back) if P0 is solid

### Monday Nov 30, 2026

- [ ] Morning: clone the repo fresh on another laptop, run `docker compose up` with no `.env`, and fix whatever breaks
- [ ] Morning: prompt 13 (README with screenshots and the architecture image)
- [ ] Afternoon: record the video on `/demo`, under 3 minutes, and upload it to YouTube as unlisted
- [ ] Afternoon: make the deck PDF
- [ ] By 6 pm: live link (optional)
- [ ] By 8 pm: submit

## Submission checklist

The brief asks for four things: a public GitHub repo that starts without secret keys, a YouTube demo of up to 3 minutes, a pitch deck PDF, and an optional live link.

### Repo

- [ ] Public, MIT licence, no `.env` or keys committed (check the git history too)
- [ ] `docker compose up` works on a fresh clone with no `.env`, and the README says to open `http://localhost:8000` in Chrome or Edge
- [ ] README lists every optional env var: `SARVAM_API_KEY`, `SARVAM_STT_MODEL`, `SARVAM_TTS_MODEL`, `SARVAM_TTS_SPEAKER`, `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`
- [ ] README has screenshots, the architecture image, the demo video link and the safety note

### Video (under 3 minutes, recorded on `/demo`, live voice)

| Time | What to show |
| --- | --- |
| 0:00–0:20 | The hook from Round 1: "सीने में गैस का दर्द" sounds like acidity, but it could be a heart attack |
| 0:20–1:30 | A patient speaks your mausi's real Haryanvi lines. Chips light up, the app asks a follow-up aloud, the patient answers by voice, and the doctor's English history fills in with the patient's words beside each symptom |
| 1:30–2:00 | Chest pain plus sweating: both screens turn red and the patient jumps to the top of the queue |
| 2:00–2:30 | "किमें दवा बता दो" gets the gentle reply; then explain-back if built |
| 2:30–3:00 | The evaluation numbers against plain translation, "runs with no keys", and "the doctor decides; the app listens and explains" |

### Deck PDF (8–10 slides)

1. Title and one-line promise
2. The problem, with the Bengaluru language-barrier evidence from Round 1
3. Users: patients in Haryana OPDs, and doctors who don't speak Haryanvi
4. Why voice: patients can't type symptoms, and dialect words have no fixed spelling
5. How it works: the pipeline diagram
6. Demo screenshots: kiosk, follow-up, red flag, doctor history
7. Evidence: your accuracy against plain translation on the 30 test sentences
8. What it depends on: Chrome's speech recognition and internet in free mode, Sarvam for better speech (optional), a doctor verifying the lexicon, and a laptop with a mic at the clinic
9. Safety: it never diagnoses or prescribes; unverified meanings are tagged; red-flag rules are reviewed by a doctor
10. Launch plan: a 2-week pilot at your mausi's OPD with about 50 patients, measuring phrases caught and minutes saved per consult; then 5 clinics; then other dialects such as Bhojpuri and Marwari

### Live link (optional bonus)

Deploy the same Dockerfile to a host that gives you HTTPS, such as Render, because the browser only allows the mic on HTTPS. Free instances can sleep when idle, so open the link once before you submit and say in the README that the first load may be slow.

## Sources

The brief and deadlines come from your hackathon dashboard (pasted in chat, 27 Nov). The idea, the patient phrases and the Round 1 evidence come from your Round 1 entry for Lakshan Setu. Phrase meanings and red-flag rules are starting guesses until your mausi confirms them.

- [Sarvam: speech-to-text REST API](https://docs.sarvam.ai/api-reference-docs/api-guides-tutorials/speech-to-text/rest-api.md)
- [Sarvam: speech-to-text overview (REST under 30 seconds, batch, streaming)](https://docs.sarvam.ai/api-reference-docs/api-guides-tutorials/speech-to-text/overview.md)
- [Sarvam changelog, 29 June 2026 (default model now saaras:v3)](https://docs.sarvam.ai/changelog/2026/6/29.md)
- [Sarvam: text-to-speech REST API](https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/rest-api/llms.txt)
- [Sarvam: text-to-speech voices](https://docs.sarvam.ai/api-reference-docs/api-guides-tutorials/text-to-speech/voices)
- [Sarvam: full docs in one file, for Copilot](https://docs.sarvam.ai/llms-full.txt)
