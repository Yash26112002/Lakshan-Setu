# Security audit and fixes

Last checked: 29 Nov 2026. What was wrong, what was done, how it was proved, and what is still open.
For the reasons behind each design choice see `docs/DECISIONS.md` (the three "Security" sections).

## Result

Every attack in the original audit is blocked. Re-run against the built Docker image in production mode, **22 of 22
attacks fail** (listed below). The tests that guard against them run on every push (`.github/workflows/ci.yml`).

| Check | Result |
|---|---|
| Server tests, SQLite | 285 passed, 1 skipped (the skipped one needs PostgreSQL) |
| Server tests, PostgreSQL 16 | 286 passed (last full run was before the speech and demo changes below; CI re-runs it) |
| Known vulnerable packages | none (`npm audit`, `pip-audit`) |
| Container | runs as uid 10001 (not root); no `.env` file, key or database address inside the image or its build history; health check passes |
| Supabase | all 9 tables have Row Level Security on; the public `anon` and `authenticated` roles have no access |
| Browser | CSP, no-framing-by-other-sites, `nosniff`, referrer and permission policies, HSTS in production; every page, the kiosk visit, the PDF downloads and `/demo` still work |

## Findings

| # | Severity | Problem | Fix | Proved by |
|---|---|---|---|---|
| 1 | Critical | Any visit could be read or changed by counting 1, 2, 3 in the address | A secret per visit (hash stored); wrong or missing secret answers 404 | `test_a_visit_number_alone_opens_nothing` and 3 more |
| 2 | Critical | Anyone could become a doctor (and every doctor sees every patient); the demo password was public | `DOCTOR_ALLOWED_EMAILS`; the server will not start in production with the demo doctor on | `test_only_approved_addresses_can_finish_signing_up` and 6 more |
| 3 | High | Supabase tables open to the public `anon` role (read and write, including `auth_tokens`) | Row Level Security on every table at startup, public roles revoked | `test_postgres_startup_turns_on_row_level_security_and_removes_public_access` (also checked live) |
| 4 | High | Doctor sign-in tokens stored in plain text, never expiring | Stored as SHA-256, expire after 24 hours, old ones deleted | `test_sign_in_tokens_are_stored_hashed_and_expire` and 2 more |
| 5 | Medium | No limits on password guessing, visit creation, speech use, request or audio size | Limits kept in the database; size caps; speech needs a visit or doctor, except short requests (300 characters, 1.5 MB) from strangers, which the kiosk needs before a visit exists, with a small allowance per address | the rate-limit and size-cap tests |
| 6 | Medium | No browser protections; API docs public | Security headers and CSP on every answer; docs off in production | `test_pages_and_answers_carry_browser_protections`, `test_production_adds_hsts_and_turns_the_api_docs_off` |
| 7 | Low | Container ran as root; Sarvam's error text passed to callers | Non-root user, health check, dropped privileges; errors logged, not passed on | `test_what_sarvam_said_is_not_passed_on_to_callers` |
| R1 | Medium | The sign-up address limit lived in one process's memory, so on a host with many instances it limited nothing | Counted in the database like the others | `test_the_signup_address_limit_is_shared_by_every_app_instance` |
| R2 | High behind a proxy | Rate limits used the connection's address; behind a proxy or Vercel that is the proxy's, so every visitor shared one allowance and locked the others out | `CLIENT_IP_HEADER` (or `FORWARDED_ALLOW_IPS`); a forged header is ignored unless configured | three tests on forged, trusted and garbage headers |
| R3 | Low | Signing in to an unknown account answered faster than a known one, revealing which accounts exist | The same password check runs either way | `test_signing_in_to_an_unknown_account_does_the_same_work_as_a_known_one` |
| R4 | Low | The Dockerfile pulled the `uv` installer as `latest` | Pinned to the version in use | build checked in CI |

### The 22 attacks (no login, no secret) that now fail
Read any of visits 1 to 11 by number; read a visit with another visit's secret; write into a visit; send someone's visit to
the doctor; read someone's prescription; download a PDF by address; ask for a PDF link without the secret; edit a real
link's signature; reuse a link on another visit; use the public demo login (off); log in with the old demo password; sign
up as a doctor with a stranger's email; use the old one-step sign-up; open doctor pages with no token; reuse a token
after sign-out; guess a password 12 times; send a 70 KB request; start 25 visits while forging a new address each time;
use speech with no login; upload 7 MB of audio; find missing browser protections; read the API docs.

## Still open (known and accepted for now)

- **Demo doctor is off in production.** The server then refuses the demo sign-in, and the website hides the demo button, the live-demo links and the `/demo` page (it asks the server whether the demo is on).
- **Every doctor can read every patient.** Right for one clinic; if you add hospitals, patients must be separated by clinic.
- **Which addresses are approved can be guessed from timing.** Sign-up for an approved address sends an email, which
  takes about a second longer than for a stranger. This tells someone which addresses are approved, never lets them in.
  Sending the email in the background would hide it but is unreliable on serverless hosts.
- **Someone can make a doctor wait 15 minutes** by failing 10 sign-ins for that doctor's account from the same address
  they are on. They cannot do it from another address.
- **Patient speech and text go to Sarvam** to be transcribed and translated. Say so in a privacy notice; add a consent line
  on the kiosk and decide how long visits are kept (India's DPDP Act applies to health data).
- **Base images** (`python:3.12-slim`, `node:22-slim`) float within their version, so rebuilds pick up security fixes.
- **The Claude Security plugin was not run**: it installs through Claude Code (`/plugin install claude-security@claude-plugins-official`, then `/claude-security`). The same method was applied by hand.

## Deploying on Vercel: what to know

Facts from [Vercel's documentation](https://vercel.com/docs/functions/limitations): a function's request body is limited to
**4.5 MB**; Python functions can be up to 500 MB and FastAPI is supported; Vercel
[overwrites `X-Forwarded-For`](https://vercel.com/docs/headers/request-headers) with the real client address, so on Vercel it cannot be
forged. Vercel runs short-lived instances, not one long-running container. Settings that are ready for that:

| Setting | Value on Vercel | Why |
|---|---|---|
| `APP_ENV` | `production` | strict rules on |
| `DEMO_DOCTOR` | `0` | required (the server refuses to start otherwise) |
| `SECRET_KEY` | a long random value | required; the disk is read-only, so no key file |
| `DOCTOR_ALLOWED_EMAILS` | your list | only these can become doctors |
| `CLIENT_IP_HEADER` | `x-forwarded-for` | rate limits count the visitor, not Vercel. **Only if every request goes through Vercel.** |
| `MAX_AUDIO_MB` | `4` | under Vercel's 4.5 MB body limit |
| `DB_POOL_SIZE` / `DB_MAX_OVERFLOW` | `1` / `0` | many instances share Supabase's connection limit |
| `DATABASE_URL` | Supabase **transaction pooler** (port 6543) | made for serverless; the app already turns prepared statements off there |
| `SKIP_DB_INIT` | `1`, and run `python scripts/init_db.py` once per deploy | not on every cold start |
| `SMTP_*`, `SARVAM_API_KEY` | as now | set in Vercel's environment settings, never in the repo |

Two things Vercel changes that need configuration, not code: the security headers on the **static pages** must be set in
`vercel.json` (Vercel serves them without going through the app), and the site needs a rewrite so `/api/*` reaches the
backend and every other path serves `index.html`.

## Before going live

HTTPS only (Vercel does this); a separate Supabase project for the live site with backups switched on; Supabase's security
advisor showing no "RLS disabled"; the settings above; a doctor account for each approved person; `docker compose` is for
local use. Re-run the test suite and `pip-audit` / `npm audit` before each release (CI does it).
