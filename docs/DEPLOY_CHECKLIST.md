# Before you deploy: checklist

Tick each box. "Expect" says what you should see. Anything that does not match: stop and fix it before going live.
Background and reasons: `docs/SECURITY_AUDIT.md`. Settings: `.env.example`.

## 0. Decide where the backend runs
- [ ] **One decision:** everything on Vercel (website plus the backend as a function), or the website on Vercel and the backend on a container host (Render, Fly...). The steps below say where they differ. Files for the choice (`vercel.json`, the function entry point) are still to be written.

## A. Accounts and secrets
- [ ] **A separate Supabase project for the live site.** Never point the live site at the development database.
- [ ] A **new, strong database password** for it (a password manager, not one you have ever typed into a chat).
- [ ] **Two-factor sign-in on** GitHub, Vercel, Supabase, Sarvam and the email account.
- [ ] **A live Sarvam key**, with a spending limit or usage alert set on Sarvam's dashboard (voice is the only thing that costs money per use).
- [ ] **Email that will reach inboxes.** A Gmail app password is fine to try with a few people. For real use send from your own domain through Brevo, Resend, Amazon SES or Zoho, and add the SPF and DKIM records they give you. Otherwise the sign-up code goes to spam.
- [ ] `SECRET_KEY` made fresh: `python -c "import secrets; print(secrets.token_urlsafe(48))"`.
- [ ] **Rotate any secret that was ever pasted into a chat, screenshot or file you shared** (the development SMTP app password and database password, if in doubt).
- [ ] The GitHub repo contains no `.env` file or key: `git ls-files | grep -i "\.env"` should list only `.env.example`.

## B. Supabase (the live project)
- [ ] Region close to your users and to where the backend runs (Mumbai for India).
- [ ] Copy the connection string from **Connect**. For Vercel functions use the **transaction pooler (port 6543)**; for a container host use the **session pooler (port 5432)**. Keep it only in the host's environment settings.
- [ ] Create the tables once from your laptop, with the live `DATABASE_URL` set in that terminal only: `python server/scripts/init_db.py`. Expect: "Database is ready."
- [ ] **Security Advisor** (Supabase dashboard) shows **no "RLS disabled"** warnings. If it does, run the SQL in `docs/DECISIONS.md` ("Database exposure").
- [ ] If the dashboard offers it, turn the **Data API off** (Project Settings): the app does not use it.
- [ ] **SSL enforcement on**, and note what backups your plan includes. Take a manual export before launch.
- [ ] Who can open the Supabase project? Only people who must.

## C. Settings to enter on the host (Production only)
Set them in Vercel under Project Settings, Environment Variables, tick **Production only**, and mark secrets Sensitive. Never put real values in the repo.

| Name | Value |
|---|---|
| `APP_ENV` | `production` |
| `DEMO_DOCTOR` | `0` (the server refuses to start without it) |
| `SECRET_KEY` | the fresh value from A |
| `DOCTOR_ALLOWED_EMAILS` | the addresses and domains allowed to be doctors |
| `DATABASE_URL` | the live Supabase string (6543 on Vercel) |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_SECURITY`, `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_FROM` | your email provider |
| `SARVAM_API_KEY` | the live key |
| `CLIENT_IP_HEADER` | `x-forwarded-for`: **only on Vercel, and only if every request really goes through Vercel** |
| `FORWARDED_ALLOW_IPS` | container host only: the proxy's address, never `*` |
| `MAX_AUDIO_MB` | `4` on Vercel (its request limit is 4.5 MB) |
| `DB_POOL_SIZE`, `DB_MAX_OVERFLOW` | `1` and `0` on Vercel |
| `SKIP_DB_INIT` | `1` on Vercel (you ran `init_db.py` in B) |

- [ ] **Previews do not get these.** In Vercel, give preview deployments a development database, or turn on Deployment Protection, so a public preview link never reaches live patient data.

## D. On your laptop, before you push
- [ ] `cd server && pytest -q`. Expect: all pass (285 passed, 1 skipped).
- [ ] `cd web && npm run build && npm audit --omit=dev`. Expect: built, "found 0 vulnerabilities".
- [ ] `pip-audit --skip-editable` in the server environment. Expect: no vulnerabilities.
- [ ] `git status`: read the list of what you are about to commit. No `.env*` files, no `var/`, no `.bak` files.
- [ ] Look at the staged text for secrets: `git diff --cached | grep -iE "password|secret|api[_-]?key|postgresql://"` and read every hit.
- [ ] After pushing, the **CI** run on GitHub is green (tests on SQLite and PostgreSQL, audits, build, image checks). This is the first time that workflow runs on GitHub: if it fails, read the log before deploying.

## E. The accuracy page
- [x] Fixed: the page used to read `var/eval.json`, which is created on your machine and never pushed, so a new deployment showed nothing. It now falls back to `data/eval/eval_report.json`, which is committed and shipped with the app.
- [ ] **Commit `data/eval/eval_report.json`** (it is a new file; `git status` should show it).
- [ ] Whenever you change the word lists, refresh it: `python server/scripts/run_eval.py --publish`, then commit. A test fails if you forget (`test_the_shipped_report_matches_what_the_matcher_does_today`).

## F. Vercel project
- [ ] Project linked to the GitHub repo; production branch is the one you intend.
- [ ] Function **region next to Supabase** (Mumbai: `bom1`): the app makes several database calls per request, so distance shows.
- [ ] Function time limit is enough for a speech request plus a translation (a few seconds).
- [ ] **Security headers on the static pages.** Vercel serves the website files itself, so the headers must be in `vercel.json` (the same set the app sends: Content-Security-Policy, `nosniff`, no framing by other sites, referrer and permissions policy, HSTS).
- [ ] A rewrite so `/api/*` reaches the backend and every other path serves `index.html` (so `/doctor/5` works on reload).
- [ ] Your own domain attached and HTTPS showing a padlock (the microphone only works over HTTPS).

## G. Right after the first deploy: try it as each person
As a stranger (no login), from a phone on mobile data:
- [ ] `https://your-site/api/health` -> `{"ok":true,"database":"ok"}`.
- [ ] `https://your-site/api/sessions/1/state` -> `404`.
- [ ] `https://your-site/api/auth/doctor/demo` -> `"enabled": false`.
- [ ] `https://your-site/docs` and `/openapi.json` do **not** show the API documentation.
- [ ] Look at the response headers of the home page (browser developer tools, Network): Content-Security-Policy and Strict-Transport-Security are there.
- [ ] Try signing up as a doctor with an address that is **not** on your list: you reach the code screen but no email arrives.

As a patient on the kiosk page, on a phone:
- [ ] Choose each of the four languages: the screen, the spoken prompt and the English line appear.
- [ ] Allow the microphone, speak a symptom: your words appear and a symptom chip shows.
- [ ] Send it to the doctor, then see the doctor's question appear and **be read aloud**; answer by tap and by voice.
- [ ] After the prescription: the medicine cards show, the kiosk **asks whether to download**, "yes" saves the PDF, and the PDF opens with Hindi, Punjabi or Marathi text drawn correctly (not boxes).

As a doctor:
- [ ] Sign up with an approved address: the **email arrives** (check spam and look at the sender name), the code works, you land on the queue.
- [ ] The patient from above is in the queue with the English summary and the patient's own words beside each symptom.
- [ ] Ask a question, write a prescription, send it, **Download PDF** works. **Close visit** removes a visit without a prescription.
- [ ] Sign in with a **throwaway** account and enter a wrong password 11 times: the 11th says to wait 15 minutes. Then, from a different network (Wi-Fi vs mobile data), a different account can still sign in. This proves the limits count each visitor, not Vercel as a whole.

In the dashboards:
- [ ] Vercel function logs: no errors, no codes, no passwords, no patient names.
- [ ] Supabase: Table Editor shows each table with RLS on; its connection graph stays low.
- [ ] Sarvam usage shows only your tests.

## H. People and policy, before real patients use it
- [ ] **A native speaker has read the Punjabi, Marathi and Haryanvi screens, prompts and prescription wording.** They were written by an AI and are marked `TODO verify` in the code; the doctor's screen tags the matching phrases "unverified". Wrong medicine instructions are a patient-safety problem.
- [ ] A **consent line on the kiosk** and a short **privacy notice**: what is stored, that the voice and text go to Sarvam to be transcribed and translated, how long visits are kept, who can see them, and how to ask for deletion. (India's DPDP Act covers health data: ask someone qualified.)
- [ ] The "this is not a diagnosis, in an emergency call 108" wording is visible (it is on the home page footer and the doctor's page).
- [ ] **A pilot first:** a few staff and patients with a doctor watching, before general use. Deploy at a quiet time: a patient in the middle of a visit when you deploy starts again.
- [ ] A named person who gets the alerts and can sign in to Vercel and Supabase if something breaks.

## I. If something goes wrong
- [ ] Know the rollback: Vercel can promote a previous deployment in one click. The database only gains columns, so older code still runs.
- [ ] To stop new sign-ups quickly: empty `DOCTOR_ALLOWED_EMAILS` (production then closes sign-up) and redeploy.
- [ ] To cut off a leaked key: change it at the provider first (Sarvam, email, Supabase password), then in Vercel, then redeploy.
