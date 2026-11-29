import { useEffect, useState } from "react";
import { useReducedMotion } from "framer-motion";
import { ArrowLeft, Check, ChevronRight, Languages as LanguagesIcon, Loader2, Lock, Mic, Minus, Plus, Square, Volume2 } from "lucide-react";
import { VoiceOffNote } from "@/components/VoiceOffNote";
import { Button } from "@/components/ui/button";
import { liveLanguages } from "@/content/site";
import { En, useEn, useEnglishHelp, useLanguage, useT } from "@/i18n";
import { api } from "@/lib/api";
import type { StoredVisit } from "@/lib/auth";
import type { CreateSessionResponse, PatientLang } from "@/lib/types";
import { cn } from "@/lib/utils";
import { useDictation } from "@/lib/voice/useDictation";
import type { Speaker } from "./PatientApp";

/** Each language is written in its own script so a patient can find theirs without reading another.
 *  The list comes from `languages` in content/site.ts (the same list the homepage uses). */
const LANGUAGES: Array<{
  code: PatientLang;
  label: string;
  htmlLang: string;
  name: string;
  chooseLine: string;
  pickLine: string;
}> = liveLanguages.map((l) => ({
  code: l.code as PatientLang,
  label: l.native,
  htmlLang: l.htmlLang,
  name: l.name,
  chooseLine: l.chooseLine ?? "",
  pickLine: l.pickLine ?? "",
}));

/** "Choose your language" in each language that has a line, one at a time. A language with no line
 *  (Haryanvi) is skipped. Nothing moves under reduced motion. */
function RotatingHeading() {
  const reduce = useReducedMotion();
  const lines = LANGUAGES.filter((l) => l.chooseLine);
  const [index, setIndex] = useState(0);
  const [shown, setShown] = useState(true);

  useEffect(() => {
    if (reduce || lines.length < 2) return;
    let swap: number | undefined;
    const every = window.setInterval(() => {
      setShown(false);
      swap = window.setTimeout(() => {
        setIndex((i) => (i + 1) % lines.length);
        setShown(true);
      }, 200);
    }, 2500);
    return () => {
      window.clearInterval(every);
      window.clearTimeout(swap);
    };
  }, [reduce, lines.length]);

  const line = lines[index] ?? lines[0];
  return (
    <>
      <h1 className="font-display text-[34px] leading-tight text-ink sm:text-[40px]">
        <span className="sr-only">Choose your language</span>
        {line && (
          <span
            aria-hidden="true"
            lang={line.htmlLang}
            className={cn("block min-h-[2.4em] transition-opacity duration-200 sm:min-h-0", shown ? "opacity-100" : "opacity-0")}
          >
            {line.chooseLine}
          </span>
        )}
      </h1>
      {/* Always shown here: no language has been chosen yet, so the toggle cannot be relied on. */}
      <p lang="en" aria-hidden="true" className="mt-1 text-[18px] text-ink-muted">
        Choose your language
      </p>
    </>
  );
}

function LanguageStep({ onPick, selected }: { onPick: (lang: PatientLang) => void; selected: PatientLang | null }) {
  const { on } = useEnglishHelp();
  return (
    <section className="rounded-[28px] border border-line bg-paper p-7 shadow-slip sm:p-10">
      <span className="flex h-14 w-14 items-center justify-center rounded-full bg-stamp-soft text-stamp">
        <LanguagesIcon className="h-7 w-7" strokeWidth={1.75} aria-hidden="true" />
      </span>
      <div className="mt-4">
        <RotatingHeading />
      </div>

      <div className={cn("mt-8 grid gap-4 sm:grid-cols-2", LANGUAGES.length >= 5 && "lg:grid-cols-3")}>
        {LANGUAGES.map((l) => {
          const current = selected === l.code;
          return (
            <button
              key={l.code}
              type="button"
              aria-pressed={current}
              onClick={() => onPick(l.code)}
              className={cn(
                "group flex min-h-[132px] items-center justify-between gap-4 rounded-[22px] border-2 p-6 text-left transition-colors",
                current ? "border-stamp bg-stamp-soft" : "border-line bg-paper hover:border-stamp/40"
              )}
            >
              <span className="flex flex-col gap-1">
                <span lang={l.htmlLang} className="text-[36px] font-bold leading-tight text-ink">
                  {l.label}
                </span>
                {l.pickLine && (
                  <span lang={l.htmlLang} className="text-[18px] text-ink-muted">
                    {l.pickLine}
                  </span>
                )}
                <span lang="en" className="text-[14px] text-ink-faint">
                  {l.name}
                </span>
              </span>
              <span
                aria-hidden="true"
                className={cn(
                  "flex h-12 w-12 shrink-0 items-center justify-center rounded-full transition-colors",
                  current ? "bg-stamp text-white" : "bg-canvas text-ink group-hover:bg-stamp group-hover:text-white"
                )}
              >
                {current ? <Check className="h-6 w-6" /> : <ChevronRight className="h-6 w-6" />}
              </span>
            </button>
          );
        })}
      </div>

      {on && (
        <ul lang="en" className="mt-8 flex flex-col gap-2 border-t border-line pt-5 text-[15px] text-ink-muted">
          <li className="flex items-center gap-3">
            <Mic className="h-[18px] w-[18px] shrink-0 text-ink-faint" strokeWidth={1.75} aria-hidden="true" />
            You can speak or type. Every screen is read aloud.
          </li>
          <li className="flex items-center gap-3">
            <Lock className="h-[18px] w-[18px] shrink-0 text-ink-faint" strokeWidth={1.75} aria-hidden="true" />
            What you say is only for the doctor.
          </li>
        </ul>
      )}
    </section>
  );
}

export function SignupStage({ speaker, onCreated }: { speaker: Speaker; onCreated: (v: StoredVisit) => void }) {
  const t = useT();
  const en = useEn();
  const { on: helpOn } = useEnglishHelp();
  const { lang, setLang, htmlLang } = useLanguage();
  const [step, setStep] = useState<"language" | "details">("language");
  // Only set once the patient has tapped a language, so a first visit shows no tile as already chosen.
  const [picked, setPicked] = useState<PatientLang | null>(null);
  const [name, setName] = useState("");
  const [age, setAge] = useState("");
  const [sex, setSex] = useState<"M" | "F" | "O" | null>(null);
  const [errors, setErrors] = useState<{ name?: boolean; age?: boolean; server?: boolean }>({});
  const [busy, setBusy] = useState(false);

  const dictation = useDictation(lang, (text) => setName(t.signup.cleanName(text)));

  if (step === "language") {
    return (
      <LanguageStep
        selected={picked}
        onPick={(l) => {
          setLang(l);
          setPicked(l);
          setStep("details");
        }}
      />
    );
  }

  const ageNum = Number(age);
  const bumpAge = (d: number) => {
    const next = Math.min(120, Math.max(0, (Number.isFinite(ageNum) && age !== "" ? ageNum : 30) + d));
    setAge(String(next));
  };

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    const next: typeof errors = {};
    if (!name.trim()) next.name = true;
    if (age === "" || !Number.isInteger(ageNum) || ageNum < 0 || ageNum > 120) next.age = true;
    setErrors(next);
    if (next.name || next.age) return;

    setBusy(true);
    try {
      const res = await api.post<CreateSessionResponse>("/sessions", {
        name: name.trim(),
        age: ageNum,
        sex: sex ?? undefined,
        language: lang,
      });
      onCreated({ id: res.id, token_no: res.token_no, name: name.trim(), language: res.language, token: res.visit_token });
    } catch {
      setErrors({ server: true });
    } finally {
      setBusy(false);
    }
  };

  const sexes: Array<{ code: "M" | "F" | "O"; label: string; english: string }> = [
    { code: "F", label: t.signup.sexes.F, english: en.signup.sexes.F },
    { code: "M", label: t.signup.sexes.M, english: en.signup.sexes.M },
    { code: "O", label: t.signup.sexes.O, english: en.signup.sexes.O },
  ];
  const chosen = LANGUAGES.find((l) => l.code === lang);

  return (
    // With English help on the screen carries extra lines, so spacing and titles tighten to keep it on one tablet screen.
    <section className={cn("rounded-[28px] border border-line bg-paper p-7 shadow-slip", helpOn ? "sm:p-8" : "sm:p-10")}>
      <button
        type="button"
        onClick={() => setStep("language")}
        className="mb-5 inline-flex items-center gap-2 rounded-lg px-2 py-1 text-left text-[17px] font-semibold text-stamp hover:bg-stamp-soft/60"
      >
        <ArrowLeft className="h-4 w-4 shrink-0" aria-hidden="true" />
        <span>
          <span lang={chosen?.htmlLang} className="block leading-tight">{chosen?.label}</span>
          <En size="sm" className="mt-0 text-stamp">Change language</En>
        </span>
      </button>
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1
            lang={htmlLang}
            className={cn("font-display leading-tight text-ink", helpOn ? "text-[40px]" : "text-[44px] sm:text-[52px]")}
          >
            {t.signup.title}
          </h1>
          <En>{en.signup.title}</En>
          <p
            lang={htmlLang}
            className={cn("mt-2 max-w-[30rem] leading-snug text-ink-muted", helpOn ? "text-[20px]" : "text-[22px]")}
          >
            {t.signup.subtitle}
          </p>
          <En>{en.signup.subtitle}</En>
        </div>
        <Button type="button" variant="outline" size="lg" onClick={() => void speaker.say(t.signup.intro)} className="shrink-0">
          <Volume2 className="h-6 w-6 shrink-0" aria-hidden="true" />
          <span className="flex flex-col items-start leading-tight">
            <span lang={htmlLang}>{t.signup.listen}</span>
            <En size="sm" className="mt-0">{en.signup.listen}</En>
          </span>
        </Button>
      </div>

      <form onSubmit={submit} noValidate className={cn("flex flex-col", helpOn ? "mt-6 gap-5" : "mt-9 gap-7")} lang={htmlLang}>
        <div>
          <label htmlFor="p-name" className="label text-[19px]">
            {t.signup.nameLabel}
            <En>{en.signup.nameLabel}</En>
          </label>
          <div className="flex items-start gap-3">
            <input
              id="p-name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder={t.signup.namePlaceholder}
              autoComplete="off"
              aria-invalid={!!errors.name}
              className="field h-[72px] flex-1 text-[26px]"
            />
            <div className="flex w-[84px] shrink-0 flex-col items-center">
              <button
                type="button"
                onClick={dictation.toggle}
                disabled={!dictation.supported || dictation.transcribing}
                aria-label={dictation.listening ? t.signup.dictationStop : t.signup.dictationStart}
                className={cn(
                  "flex h-[72px] w-[72px] shrink-0 items-center justify-center rounded-2xl text-white transition-colors disabled:opacity-40",
                  dictation.listening ? "bg-alert" : "bg-stamp hover:bg-stamp-deep"
                )}
              >
                {dictation.transcribing ? (
                  <Loader2 className="h-7 w-7 animate-spin" />
                ) : dictation.listening ? (
                  <Square className="h-7 w-7" />
                ) : (
                  <Mic className="h-8 w-8" />
                )}
              </button>
              <En size="sm" className="text-center">
                {dictation.listening ? en.signup.dictationStop : en.signup.dictationStart}
              </En>
            </div>
          </div>
          <VoiceOffNote className="mt-2" />
          {errors.name && (
            <p className="mt-2 text-[17px] font-semibold text-alert">
              {t.signup.nameError}
              <En className="font-normal text-alert">{en.signup.nameError}</En>
            </p>
          )}
        </div>

        <div className={cn("grid sm:grid-cols-[auto_1fr]", helpOn ? "gap-5" : "gap-7")}>
          <div>
            <label htmlFor="p-age" className="label text-[19px]">
              {t.signup.ageLabel}
              <En>{en.signup.ageLabel}</En>
            </label>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => bumpAge(-1)}
                aria-label={t.signup.ageDown}
                className="flex h-[72px] w-16 items-center justify-center rounded-2xl border border-line bg-canvas text-ink hover:border-stamp/40"
              >
                <Minus className="h-6 w-6" />
              </button>
              <input
                id="p-age"
                inputMode="numeric"
                value={age}
                onChange={(e) => setAge(e.target.value.replace(/\D/g, "").slice(0, 3))}
                placeholder="—"
                aria-invalid={!!errors.age}
                className="field tabular h-[72px] w-28 text-center text-[30px] font-bold"
              />
              <button
                type="button"
                onClick={() => bumpAge(1)}
                aria-label={t.signup.ageUp}
                className="flex h-[72px] w-16 items-center justify-center rounded-2xl border border-line bg-canvas text-ink hover:border-stamp/40"
              >
                <Plus className="h-6 w-6" />
              </button>
            </div>
            {errors.age && (
              <p className="mt-2 text-[17px] font-semibold text-alert">
                {t.signup.ageError}
                <En className="font-normal text-alert">{en.signup.ageError}</En>
              </p>
            )}
          </div>

          <fieldset>
            <legend className="label text-[19px]">
              {t.signup.sexLegend} <span className="font-normal text-ink-muted">{t.signup.optional}</span>
              <En>
                {en.signup.sexLegend} {en.signup.optional}
              </En>
            </legend>
            <div className="grid grid-cols-3 gap-2">
              {sexes.map((s) => (
                <button
                  key={s.code}
                  type="button"
                  aria-pressed={sex === s.code}
                  onClick={() => setSex(sex === s.code ? null : s.code)}
                  className={cn(
                    "flex min-h-[72px] flex-col items-center justify-center rounded-2xl border-2 px-1 py-2 text-[22px] font-semibold leading-tight transition-colors",
                    sex === s.code
                      ? "border-stamp bg-stamp-soft text-stamp"
                      : "border-line bg-paper text-ink hover:border-stamp/40"
                  )}
                >
                  {s.label}
                  <En size="sm" className={cn("mt-0.5", sex === s.code && "text-stamp")}>
                    {s.english}
                  </En>
                </button>
              ))}
            </div>
          </fieldset>
        </div>

        {errors.server && (
          <p role="alert" className="rounded-xl bg-alert-soft px-4 py-3 text-[18px] font-semibold text-alert">
            {t.signup.serverError}
            <En className="font-normal text-alert">{en.signup.serverError}</En>
          </p>
        )}

        <Button type="submit" size="xl" disabled={busy} className="w-full">
          {busy && <Loader2 className="h-6 w-6 animate-spin" aria-hidden="true" />}
          <span className="flex flex-col items-center leading-tight">
            {t.signup.next}
            <En size="sm" onDark className="mt-0.5">{en.signup.next}</En>
          </span>
        </Button>
        <p className="-mt-2 text-center text-[16px] text-ink-muted">
          {t.signup.privacy}
          <En>{en.signup.privacy}</En>
        </p>
      </form>
    </section>
  );
}
