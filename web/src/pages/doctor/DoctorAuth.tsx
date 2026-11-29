import { useState } from "react";
import { Link, Navigate, useNavigate, useSearchParams } from "react-router-dom";
import { Loader2, Stethoscope } from "lucide-react";
import { Logo } from "@/components/brand/Logo";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import { getDoctorToken, setDoctorToken } from "@/lib/auth";
import type { AuthResponse } from "@/lib/types";
import { signInAsDemo, signInWith } from "@/lib/useDoctor";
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

export default function DoctorAuth() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const next = params.get("next") || "/doctor";
  const [mode, setMode] = useState<"signin" | "signup">(params.get("mode") === "signup" ? "signup" : "signin");
  const [busy, setBusy] = useState<"form" | "demo" | null>(null);
  const [error, setError] = useState<string | null>(null);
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
      } else {
        const res = await api.post<AuthResponse>("/auth/doctor/signup", form);
        setDoctorToken(res.token);
      }
      go();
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
              }}
            >
              {mode === "signin" ? "Create an account" : "Sign in"}
            </button>
          </p>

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
                minLength={6}
                autoComplete={mode === "signin" ? "current-password" : "new-password"}
                placeholder={mode === "signup" ? "At least 6 characters" : ""}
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

            {error && (
              <p role="alert" className="rounded-xl bg-alert-soft px-4 py-3 text-[15px] font-semibold text-alert">
                {error}
              </p>
            )}

            <Button type="submit" size="lg" disabled={busy !== null} className={cn("mt-2 w-full")}>
              {busy === "form" && <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />}
              {mode === "signin" ? "Sign in" : "Create account"}
            </Button>
          </form>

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
