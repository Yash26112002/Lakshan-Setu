import { useEffect, useRef, useState } from "react";
import { Link, Navigate, useNavigate, useSearchParams } from "react-router-dom";
import { Loader2, Stethoscope } from "lucide-react";
import { Logo } from "@/components/brand/Logo";
import { Button } from "@/components/ui/button";
import { ApiError, api } from "@/lib/api";
import { getDoctorToken, setDoctorToken } from "@/lib/auth";
import type { AuthResponse } from "@/lib/types";
import { useConfig } from "@/lib/useConfig";
import { signInAsDemo, signInWith, useDemoEnabled } from "@/lib/useDoctor";
import { cn } from "@/lib/utils";

const SPECIALTIES = [
  "General Physician",
  "Family Medicine",
  "Internal Medicine",
  "Paediatrics",
  "Obstetrics and Gynaecology",
  "Community Medicine",
  "Other",
];

interface StartResponse {
  challenge_id: string;
  email_masked: string;
  expires_in: number;
  resend_in: number;
}

interface Challenge {
  id: string;
  masked: string;
  resendIn: number;
}

const clock = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;

/** Step 2 of sign-up: the 6-digit code that was emailed. One input, so pasting and phone autofill work. */
function CodeStep({
  challenge,
  onBack,
  onVerified,
  emailNote,
}: {
  challenge: Challenge;
  onBack: () => void;
  onVerified: (token: string) => void;
  emailNote: boolean;
}) {
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [triesLeft, setTriesLeft] = useState<number | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState<"verify" | "resend" | null>(null);
  const [resendIn, setResendIn] = useState(challenge.resendIn);
  const [announce, setAnnounce] = useState(false);
  const [focusResend, setFocusResend] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const resendRef = useRef<HTMLButtonElement>(null);
  const tried = useRef("");

  // Count down once a second. Screen readers are told only when the button appears, not every second.
  useEffect(() => {
    if (resendIn <= 0) return;
    const t = window.setTimeout(() => {
      setResendIn((n) => n - 1);
      if (resendIn - 1 <= 0) setAnnounce(true);
    }, 1000);
    return () => window.clearTimeout(t);
  }, [resendIn]);

  // After an expired or locked code the next step is a new code: move focus to that button as soon as it exists.
  useEffect(() => {
    if (focusResend && resendIn <= 0) {
      resendRef.current?.focus();
      setFocusResend(false);
    }
  }, [focusResend, resendIn]);

  const verify = async (value: string) => {
    setBusy("verify");
    setError(null);
    setNotice(null);
    try {
      const res = await api.post<AuthResponse>("/auth/doctor/signup/verify", { challenge_id: challenge.id, code: value });
      onVerified(res.token);
    } catch (err) {
      tried.current = "";
      setCode("");
      if (err instanceof ApiError) {
        setError(err.message);
        const left = err.data.attempts_left;
        setTriesLeft(typeof left === "number" ? left : null);
        if (err.status === 410 || err.status === 429) setFocusResend(true);
      } else {
        setError("Something went wrong. Try again.");
      }
    } finally {
      setBusy(null);
    }
  };

  // The input is disabled while a code is being checked; put the cursor back once it is free again.
  useEffect(() => {
    if (busy === null && !focusResend) inputRef.current?.focus();
  }, [busy, focusResend]);

  const resend = async () => {
    setBusy("resend");
    setError(null);
    setTriesLeft(null);
    try {
      const res = await api.post<{ expires_in: number; resend_in: number }>("/auth/doctor/signup/resend", {
        challenge_id: challenge.id,
      });
      setResendIn(res.resend_in);
      setAnnounce(false);
      setNotice("We sent a new code.");
      tried.current = "";
      setCode("");
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
        const wait = err.data.retry_after;
        if (typeof wait === "number") {
          setResendIn(wait);
          setAnnounce(false);
        }
      } else {
        setError("Something went wrong. Try again.");
      }
    } finally {
      setBusy(null);
    }
  };

  // Six digits entered: verify straight away (the button does the same).
  useEffect(() => {
    if (code.length === 6 && busy === null && tried.current !== code) {
      tried.current = code;
      void verify(code);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [code]);

  return (
    <div>
      <p className="mt-2 text-[17px] text-ink-muted">
        If <span className="font-semibold text-ink">{challenge.masked}</span> is approved for doctor accounts, we sent it a
        6-digit code. It expires in 10 minutes.
      </p>
      {emailNote && (
        <p className="mt-3 rounded-xl bg-marigold-soft px-4 py-3 text-[15px] text-ink">
          Email is not set up on this server. Codes appear in the server log.
        </p>
      )}

      <form
        className="mt-7 flex flex-col gap-4"
        onSubmit={(e) => {
          e.preventDefault();
          if (code.length === 6 && busy === null) void verify(code);
        }}
      >
        <div>
          <label htmlFor="d-code" className="label">6-digit code</label>
          <input
            id="d-code"
            ref={inputRef}
            className="field h-[72px] text-center font-mono text-[34px] tracking-[0.5em]"
            value={code}
            onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
            inputMode="numeric"
            autoComplete="one-time-code"
            pattern="[0-9]*"
            maxLength={6}
            autoFocus
            aria-invalid={!!error}
            aria-describedby={error ? "d-code-error" : undefined}
            disabled={busy === "verify"}
          />
          {error && (
            <p id="d-code-error" role="alert" className="mt-2 text-[15px] font-semibold text-alert">
              {error}
              {triesLeft !== null && triesLeft > 0 && (
                <span className="ml-1 font-normal">{triesLeft === 1 ? "1 try left." : `${triesLeft} tries left.`}</span>
              )}
            </p>
          )}
          {notice && !error && (
            <p role="status" className="mt-2 text-[15px] text-done">
              {notice}
            </p>
          )}
        </div>

        <Button type="submit" size="lg" disabled={code.length !== 6 || busy !== null} className="w-full">
          {busy === "verify" && <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />}
          Verify and create account
        </Button>
      </form>

      <div className="mt-6 flex flex-col items-start gap-2 text-[15px] text-ink-muted">
        {resendIn > 0 ? (
          <p>Send a new code in {clock(resendIn)}</p>
        ) : (
          <button
            ref={resendRef}
            type="button"
            onClick={() => void resend()}
            disabled={busy !== null}
            className="inline-flex items-center gap-2 font-semibold text-stamp hover:underline disabled:opacity-60"
          >
            {busy === "resend" && <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />}
            Send a new code
          </button>
        )}
        <span className="sr-only" aria-live="polite">
          {announce && resendIn <= 0 ? "You can send a new code now." : ""}
        </span>
        <button type="button" onClick={onBack} className="font-semibold text-stamp hover:underline">
          Use a different email
        </button>
        <p className="text-ink-faint">
          Can't find it? Check your spam folder. If it still does not come, ask your administrator to approve this address.
        </p>
      </div>
    </div>
  );
}

export default function DoctorAuth() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const next = params.get("next") || "/doctor";
  const [mode, setMode] = useState<"signin" | "signup">(params.get("mode") === "signup" ? "signup" : "signin");
  const [busy, setBusy] = useState<"form" | "demo" | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [challenge, setChallenge] = useState<Challenge | null>(null);
  const { data: config } = useConfig();
  const demoOn = useDemoEnabled() === true;
  const emailNote = !!config && !config.email && config.dev_email_log;
  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
    specialty: SPECIALTIES[0],
    clinic: "",
    reg_no: "",
  });

  if (getDoctorToken()) return <Navigate to={next} replace />;

  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setForm((f) => ({ ...f, [k]: e.target.value }));

  const go = () => navigate(next.startsWith("/doctor") ? next : "/doctor", { replace: true });

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setBusy("form");
    try {
      if (mode === "signin") {
        await signInWith(form.email, form.password);
        go();
      } else {
        // Step 1: nothing is created yet. We email a code; the account is made when it is entered.
        const res = await api.post<StartResponse>("/auth/doctor/signup/start", form);
        setChallenge({ id: res.challenge_id, masked: res.email_masked, resendIn: res.resend_in });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong. Try again.");
    } finally {
      setBusy(null);
    }
  };

  const demo = async () => {
    setError(null);
    setBusy("demo");
    try {
      await signInAsDemo();
      go();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not open the demo account.");
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="grid min-h-screen bg-paper lg:grid-cols-[0.9fr_1.1fr]">
      {/* Left: what the doctor gets */}
      <aside className="relative hidden flex-col justify-between overflow-hidden bg-stamp p-12 text-white lg:flex">
        <Logo inverted />
        <div>
          <p className="max-w-[26rem] font-display text-[40px] leading-[1.15]">
            Read every patient's own words before they sit down.
          </p>
          <ul className="mt-8 flex max-w-[26rem] flex-col gap-4 text-[17px] text-white/85">
            <li>Patients arrive in your queue in the order they were sent, with their own words beside each symptom.</li>
            <li>Ask a question in one tap. The patient hears it in their own language and answers by voice.</li>
            <li>Write medicines as you normally would. The patient hears them read aloud and downloads a slip.</li>
          </ul>
        </div>
        <p lang="hi" className="font-display text-[22px] text-white/70">आपकी बोली, डॉक्टर की समझ।</p>
        <svg
          viewBox="0 0 400 200"
          className="pointer-events-none absolute -right-24 bottom-24 w-[520px] opacity-15"
          aria-hidden="true"
        >
          <path d="M10 190 C 110 10, 290 10, 390 190" fill="none" stroke="#fff" strokeWidth="6" />
        </svg>
      </aside>

      {/* Right: form */}
      <main className="flex flex-col justify-center px-6 py-12 sm:px-12">
        <div className="mx-auto w-full max-w-[440px]">
          <div className="lg:hidden">
            <Logo />
          </div>
          {mode === "signup" && challenge ? (
            <>
              <h1 className="mt-8 font-display text-[36px] leading-tight text-ink lg:mt-0">Check your email</h1>
              <CodeStep
                key={challenge.id}
                challenge={challenge}
                emailNote={emailNote}
                onBack={() => {
                  setChallenge(null);
                  setError(null);
                }}
                onVerified={(token) => {
                  setDoctorToken(token);
                  go();
                }}
              />
            </>
          ) : (
            <>
              <h1 className="mt-8 font-display text-[36px] leading-tight text-ink lg:mt-0">
                {mode === "signin" ? "Doctor sign in" : "Create a doctor account"}
              </h1>
              <p className="mt-2 text-[17px] text-ink-muted">
                {mode === "signin" ? "New here? " : "Already have an account? "}
                <button
                  type="button"
                  className="font-semibold text-stamp hover:underline"
                  onClick={() => {
                    setMode(mode === "signin" ? "signup" : "signin");
                    setError(null);
                    setChallenge(null);
                  }}
                >
                  {mode === "signin" ? "Create an account" : "Sign in"}
                </button>
              </p>

              {/* Only offered where the demo doctor is switched on (never in production). */}
              {demoOn && (
                <>
                  <button
                    type="button"
                    onClick={() => void demo()}
                    disabled={busy !== null}
                    className="mt-7 flex w-full items-center gap-4 rounded-2xl border-2 border-dashed border-marigold bg-marigold-soft px-5 py-4 text-left transition-colors hover:bg-marigold-soft/70 disabled:opacity-60"
                  >
                    <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-marigold text-ink">
                      {busy === "demo" ? <Loader2 className="h-5 w-5 animate-spin" /> : <Stethoscope className="h-5 w-5" />}
                    </span>
                    <span>
                      <span className="block text-[17px] font-bold text-ink">Try it with the demo doctor</span>
                      <span className="block text-[15px] text-ink-muted">One click, no sign-up. For judges and quick tests.</span>
                    </span>
                  </button>

                  <div className="my-7 flex items-center gap-4 text-[14px] text-ink-faint">
                    <span className="h-px flex-1 bg-line" /> or use your own account <span className="h-px flex-1 bg-line" />
                  </div>
                </>
              )}

              <form onSubmit={submit} className="flex flex-col gap-4">
                {mode === "signup" && (
                  <div>
                    <label htmlFor="d-name" className="label">Full name</label>
                    <input id="d-name" className="field" value={form.name} onChange={set("name")} placeholder="Dr. Anil Kumar" required minLength={2} autoComplete="name" />
                  </div>
                )}
                <div>
                  <label htmlFor="d-email" className="label">Email</label>
                  <input id="d-email" type="email" className="field" value={form.email} onChange={set("email")} placeholder="you@hospital.in" required autoComplete="email" />
                </div>
                <div>
                  <label htmlFor="d-pass" className="label">Password</label>
                  <input
                    id="d-pass"
                    type="password"
                    className="field"
                    value={form.password}
                    onChange={set("password")}
                    required
                    minLength={mode === "signup" ? 8 : undefined}
                    autoComplete={mode === "signin" ? "current-password" : "new-password"}
                    placeholder={mode === "signup" ? "At least 8 characters" : ""}
                  />
                </div>
                {mode === "signup" && (
                  <>
                    <div>
                      <label htmlFor="d-spec" className="label">Specialty</label>
                      <select id="d-spec" className="field" value={form.specialty} onChange={set("specialty")}>
                        {SPECIALTIES.map((s) => (
                          <option key={s}>{s}</option>
                        ))}
                      </select>
                    </div>
                    <div className="grid gap-4 sm:grid-cols-[1.4fr_1fr]">
                      <div>
                        <label htmlFor="d-clinic" className="label">Hospital or clinic</label>
                        <input id="d-clinic" className="field" value={form.clinic} onChange={set("clinic")} placeholder="CHC Rohtak" />
                      </div>
                      <div>
                        <label htmlFor="d-reg" className="label">
                          Reg. no. <span className="font-normal text-ink-faint">(optional)</span>
                        </label>
                        <input id="d-reg" className="field" value={form.reg_no} onChange={set("reg_no")} placeholder="HMC 12345" />
                      </div>
                    </div>
                  </>
                )}

                {mode === "signup" && (
              <p className="text-[14px] text-ink-muted">
                Doctor accounts are for approved email addresses only. We email a code to confirm it is yours.
              </p>
            )}
            {mode === "signup" && emailNote && (
                  <p className="rounded-xl bg-marigold-soft px-4 py-3 text-[15px] text-ink">
                    Email is not set up on this server. Codes appear in the server log.
                  </p>
                )}

                {error && (
                  <p role="alert" className="rounded-xl bg-alert-soft px-4 py-3 text-[15px] font-semibold text-alert">
                    {error}
                  </p>
                )}

                <Button type="submit" size="lg" disabled={busy !== null} className={cn("mt-2 w-full")}>
                  {busy === "form" && <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />}
                  {mode === "signin" ? "Sign in" : "Send code"}
                </Button>
              </form>
            </>
          )}

          <p className="mt-8 text-center text-[15px] text-ink-muted">
            Looking for the patient screen?{" "}
            <Link to="/patient" className="font-semibold text-stamp hover:underline">
              Open the kiosk
            </Link>
          </p>
        </div>
      </main>
    </div>
  );
}
