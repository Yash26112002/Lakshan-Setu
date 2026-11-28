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
- Fonts: Mukta for all UI text (Hindi and English); Tiro Devanagari Hindi (`font-display`) for headings
  and the patient's words. Self-hosted with @fontsource; the PDF uses the TTFs in server/app/assets/fonts.
- Colours (tailwind.config.js): ink #16204A, stamp (primary) #2B3FA0, canvas #F3F5FA, marigold #F2A20C
  (the `.hl` highlighter on patient words), alert #C42B1C, done #1F7A4A. Sentence case, no all-caps labels.
- Doctor routes need sign-in (Authorization: Bearer). Patient routes are keyed by visit id.
- Visit status: intake → follow_up → waiting → in_consult → done | seen (see server/app/models.py).
- Homepage copy, founders and the demo video id live in web/src/content/site.ts.
- Patient screen: one main action at a time, buttons at least 64 px tall, every prompt spoken and shown.
- Small, working steps. After each step, list the command that proves it works.


## vexp <!-- vexp v3.5.4 -->

### Context strategy: call run_pipeline ONCE at task start
If the task already names the files/symbols to touch, skip run_pipeline. Otherwise one
`run_pipeline({ "task": "..." })` returns ranked pivot files with line ranges and
blast radius. Do NOT open files one by one to find your way around - every extra
tool call costs a turn. Call it again ONLY when the task moves to a new area.
`get_skeleton` for files to understand, not edit. `verify_done` before calling a
multi-file task complete, then RUN the tests it names.

### Query shape (do this)
Anchor the task on real identifiers (ClassName, functionName) or file paths:
`run_pipeline({ "task": "fix JWT expiry in AuthService.validateToken" })`

vexp runs entirely on this machine, index in `.vexp/`;
`run_pipeline` transmits nothing to any external service.
On `status: "degraded"` or 0 pivots the index is still building - use your own tools.
For literal string sweeps use your native search - do NOT route text sweeps through vexp.
Repo SOURCE only: logs, dist/, node_modules/ and files outside the repo are NOT indexed.
<!-- /vexp -->