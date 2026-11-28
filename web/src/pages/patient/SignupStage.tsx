import { useState } from "react";
import { Loader2, Mic, Minus, Plus, Square, Volume2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import type { StoredVisit } from "@/lib/auth";
import type { CreateSessionResponse } from "@/lib/types";
import { cn } from "@/lib/utils";
import { useDictation } from "@/lib/voice/useDictation";
import type { Speaker } from "./PatientApp";

const INTRO_HI = "नमस्ते! अपना नाम और उम्र बताइए। फिर अपनी तकलीफ़ बोलकर बताइए।";

const SEXES: Array<{ code: "M" | "F" | "O"; label: string }> = [
  { code: "F", label: "महिला" },
  { code: "M", label: "पुरुष" },
  { code: "O", label: "अन्य" },
];

export function SignupStage({ speaker, onCreated }: { speaker: Speaker; onCreated: (v: StoredVisit) => void }) {
  const [name, setName] = useState("");
  const [age, setAge] = useState("");
  const [sex, setSex] = useState<"M" | "F" | "O" | null>(null);
  const [errors, setErrors] = useState<{ name?: string; age?: string; server?: string }>({});
  const [busy, setBusy] = useState(false);

  const dictation = useDictation("hi-IN", (text) => {
    setName(text.replace(/[।.,]/g, "").replace(/^(मेरा नाम|नाम)\s*/, "").replace(/\s*(है|हैं)$/, "").trim());
    dictation.stop();
  });

  const ageNum = Number(age);
  const bumpAge = (d: number) => {
    const next = Math.min(120, Math.max(0, (Number.isFinite(ageNum) && age !== "" ? ageNum : 30) + d));
    setAge(String(next));
  };

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    const next: typeof errors = {};
    if (!name.trim()) next.name = "अपना नाम लिखिए या बोलिए।";
    if (age === "" || !Number.isInteger(ageNum) || ageNum < 0 || ageNum > 120) next.age = "उम्र लिखिए (0 से 120 साल)।";
    setErrors(next);
    if (next.name || next.age) return;

    setBusy(true);
    try {
      const res = await api.post<CreateSessionResponse>("/sessions", {
        name: name.trim(),
        age: ageNum,
        sex: sex ?? undefined,
      });
      dictation.stop();
      onCreated({ id: res.id, token_no: res.token_no, name: name.trim() });
    } catch {
      setErrors({ server: "सर्वर से जुड़ नहीं पाए। इंटरनेट देखकर फिर से दबाइए।" });
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="rounded-[28px] border border-line bg-paper p-7 shadow-slip sm:p-10">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 lang="hi" className="font-display text-[44px] leading-tight text-ink sm:text-[52px]">
            नमस्ते
          </h1>
          <p lang="hi" className="mt-2 max-w-[30rem] text-[22px] leading-snug text-ink-muted">
            अपना नाम और उम्र बताइए। फिर अपनी तकलीफ़ बोलकर बताइए।
          </p>
        </div>
        <Button type="button" variant="outline" size="lg" onClick={() => void speaker.say(INTRO_HI)} className="shrink-0">
          <Volume2 className="h-6 w-6" aria-hidden="true" />
          <span lang="hi">सुनें</span>
        </Button>
      </div>

      <form onSubmit={submit} noValidate className="mt-9 flex flex-col gap-7" lang="hi">
        <div>
          <label htmlFor="p-name" className="label text-[19px]">
            आपका नाम
          </label>
          <div className="flex gap-3">
            <input
              id="p-name"
              value={dictation.listening && dictation.interim ? dictation.interim : name}
              onChange={(e) => setName(e.target.value)}
              placeholder="जैसे: कमला देवी"
              autoComplete="off"
              aria-invalid={!!errors.name}
              className="field h-[72px] flex-1 text-[26px]"
            />
            {dictation.supported && (
              <button
                type="button"
                onClick={dictation.toggle}
                aria-label={dictation.listening ? "रुकें" : "नाम बोलकर लिखें"}
                className={cn(
                  "flex h-[72px] w-[72px] shrink-0 items-center justify-center rounded-2xl text-white transition-colors",
                  dictation.listening ? "bg-alert" : "bg-stamp hover:bg-stamp-deep"
                )}
              >
                {dictation.listening ? <Square className="h-7 w-7" /> : <Mic className="h-8 w-8" />}
              </button>
            )}
          </div>
          {errors.name && <p className="mt-2 text-[17px] font-semibold text-alert">{errors.name}</p>}
        </div>

        <div className="grid gap-7 sm:grid-cols-[auto_1fr]">
          <div>
            <label htmlFor="p-age" className="label text-[19px]">
              उम्र (साल)
            </label>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => bumpAge(-1)}
                aria-label="उम्र एक कम"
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
                aria-label="उम्र एक ज़्यादा"
                className="flex h-[72px] w-16 items-center justify-center rounded-2xl border border-line bg-canvas text-ink hover:border-stamp/40"
              >
                <Plus className="h-6 w-6" />
              </button>
            </div>
            {errors.age && <p className="mt-2 text-[17px] font-semibold text-alert">{errors.age}</p>}
          </div>

          <fieldset>
            <legend className="label text-[19px]">
              आप हैं <span className="font-normal text-ink-muted">(चाहें तो)</span>
            </legend>
            <div className="grid grid-cols-3 gap-2">
              {SEXES.map((s) => (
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
          आगे बढ़ें
        </Button>
        <p className="-mt-2 text-center text-[16px] text-ink-muted">आपकी बात सिर्फ़ डॉक्टर के लिए है।</p>
      </form>
    </section>
  );
}
