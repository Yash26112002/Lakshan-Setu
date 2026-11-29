import { useState } from "react";
import { ArrowLeft, Loader2, Mic, Minus, Plus, Square, Volume2 } from "lucide-react";
import { VoiceOffNote } from "@/components/VoiceOffNote";
import { Button } from "@/components/ui/button";
import { liveLanguages } from "@/content/site";
import { useLanguage, useT } from "@/i18n";
import { api } from "@/lib/api";
import type { StoredVisit } from "@/lib/auth";
import type { CreateSessionResponse, PatientLang } from "@/lib/types";
import { cn } from "@/lib/utils";
import { useDictation } from "@/lib/voice/useDictation";
import type { Speaker } from "./PatientApp";

/** Each language is written in its own script so a patient can find theirs without reading another. */
/** The list comes from `languages` in content/site.ts (the same list the homepage uses). */
const LANGUAGES: Array<{ code: PatientLang; label: string; htmlLang: string }> = liveLanguages.map((l) => ({
  code: l.code as PatientLang,
  label: l.native,
  htmlLang: l.htmlLang,
}));

function LanguageStep({ onPick }: { onPick: (lang: PatientLang) => void }) {
  const { lang } = useLanguage();
  return (
    <section className="rounded-[28px] border border-line bg-paper p-7 shadow-slip sm:p-10">
      <h1 className="font-display text-[40px] leading-tight text-ink sm:text-[48px]">
        <span lang="hi">भाषा चुनिए</span>
        <span className="mx-3 text-ink-faint" aria-hidden="true">·</span>
        <span lang="pa">ਭਾਸ਼ਾ ਚੁਣੋ</span>
        <span className="mx-3 text-ink-faint" aria-hidden="true">·</span>
        <span lang="mr">भाषा निवडा</span>
      </h1>
      <div className="mt-9 grid gap-4 sm:grid-cols-2">
        {LANGUAGES.map((l) => (
          <button
            key={l.code}
            type="button"
            lang={l.htmlLang}
            aria-pressed={lang === l.code}
            onClick={() => onPick(l.code)}
            className={cn(
              "flex h-[140px] items-center justify-center rounded-[22px] border-2 px-4 text-[38px] font-bold transition-colors",
              lang === l.code
                ? "border-stamp bg-stamp-soft text-stamp"
                : "border-line bg-paper text-ink hover:border-stamp/40 hover:bg-stamp-soft/50"
            )}
          >
            {l.label}
          </button>
        ))}
      </div>
    </section>
  );
}

export function SignupStage({ speaker, onCreated }: { speaker: Speaker; onCreated: (v: StoredVisit) => void }) {
  const t = useT();
  const { lang, setLang, htmlLang } = useLanguage();
  const [step, setStep] = useState<"language" | "details">("language");
  const [name, setName] = useState("");
  const [age, setAge] = useState("");
  const [sex, setSex] = useState<"M" | "F" | "O" | null>(null);
  const [errors, setErrors] = useState<{ name?: string; age?: string; server?: string }>({});
  const [busy, setBusy] = useState(false);

  const dictation = useDictation(lang, (text) => setName(t.signup.cleanName(text)));

  if (step === "language") {
    return (
      <LanguageStep
        onPick={(l) => {
          setLang(l);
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
    if (!name.trim()) next.name = t.signup.nameError;
    if (age === "" || !Number.isInteger(ageNum) || ageNum < 0 || ageNum > 120) next.age = t.signup.ageError;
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
      onCreated({ id: res.id, token_no: res.token_no, name: name.trim(), language: res.language });
    } catch {
      setErrors({ server: t.signup.serverError });
    } finally {
      setBusy(false);
    }
  };

  const sexes: Array<{ code: "M" | "F" | "O"; label: string }> = [
    { code: "F", label: t.signup.sexes.F },
    { code: "M", label: t.signup.sexes.M },
    { code: "O", label: t.signup.sexes.O },
  ];

  return (
    <section className="rounded-[28px] border border-line bg-paper p-7 shadow-slip sm:p-10">
      <button
        type="button"
        onClick={() => setStep("language")}
        className="mb-5 inline-flex items-center gap-2 rounded-lg px-2 py-1 text-[17px] font-semibold text-stamp hover:bg-stamp-soft/60"
      >
        <ArrowLeft className="h-4 w-4" aria-hidden="true" />
        <span lang={LANGUAGES.find((l) => l.code === lang)?.htmlLang}>{LANGUAGES.find((l) => l.code === lang)?.label}</span>
      </button>
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 lang={htmlLang} className="font-display text-[44px] leading-tight text-ink sm:text-[52px]">
            {t.signup.title}
          </h1>
          <p lang={htmlLang} className="mt-2 max-w-[30rem] text-[22px] leading-snug text-ink-muted">
            {t.signup.subtitle}
          </p>
        </div>
        <Button type="button" variant="outline" size="lg" onClick={() => void speaker.say(t.signup.intro)} className="shrink-0">
          <Volume2 className="h-6 w-6" aria-hidden="true" />
          <span lang={htmlLang}>{t.signup.listen}</span>
        </Button>
      </div>

      <form onSubmit={submit} noValidate className="mt-9 flex flex-col gap-7" lang={htmlLang}>
        <div>
          <label htmlFor="p-name" className="label text-[19px]">
            {t.signup.nameLabel}
          </label>
          <div className="flex gap-3">
            <input
              id="p-name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder={t.signup.namePlaceholder}
              autoComplete="off"
              aria-invalid={!!errors.name}
              className="field h-[72px] flex-1 text-[26px]"
            />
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
          </div>
          <VoiceOffNote className="mt-2" />
          {errors.name && <p className="mt-2 text-[17px] font-semibold text-alert">{errors.name}</p>}
        </div>

        <div className="grid gap-7 sm:grid-cols-[auto_1fr]">
          <div>
            <label htmlFor="p-age" className="label text-[19px]">
              {t.signup.ageLabel}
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
            {errors.age && <p className="mt-2 text-[17px] font-semibold text-alert">{errors.age}</p>}
          </div>

          <fieldset>
            <legend className="label text-[19px]">
              {t.signup.sexLegend} <span className="font-normal text-ink-muted">{t.signup.optional}</span>
            </legend>
            <div className="grid grid-cols-3 gap-2">
              {sexes.map((s) => (
                <button
                  key={s.code}
                  type="button"
                  aria-pressed={sex === s.code}
                  onClick={() => setSex(sex === s.code ? null : s.code)}
                  className={cn(
                    "h-[72px] rounded-2xl border-2 text-[22px] font-semibold transition-colors",
                    sex === s.code
                      ? "border-stamp bg-stamp-soft text-stamp"
                      : "border-line bg-paper text-ink hover:border-stamp/40"
                  )}
                >
                  {s.label}
                </button>
              ))}
            </div>
          </fieldset>
        </div>

        {errors.server && (
          <p role="alert" className="rounded-xl bg-alert-soft px-4 py-3 text-[18px] font-semibold text-alert">
            {errors.server}
          </p>
        )}

        <Button type="submit" size="xl" disabled={busy} className="w-full">
          {busy && <Loader2 className="h-6 w-6 animate-spin" aria-hidden="true" />}
          {t.signup.next}
        </Button>
        <p className="-mt-2 text-center text-[16px] text-ink-muted">{t.signup.privacy}</p>
      </form>
    </section>
  );
}
