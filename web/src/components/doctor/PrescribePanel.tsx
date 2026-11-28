import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2, Mic, Moon, Plus, Send, Square, Sun, Sunrise, Trash2, Wand2 } from "lucide-react";
import { VoiceOffNote } from "@/components/VoiceOffNote";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import { adviceText, explainText, rxLang } from "@/lib/rxText";
import type { AdviceItem, PatientLang, RxItem, RxLine, RxParseResponse } from "@/lib/types";
import { cn } from "@/lib/utils";
import { useDictation } from "@/lib/voice/useDictation";

const COMMON_MEDICINES = [
  "Paracetamol", "Ibuprofen", "Diclofenac", "Pantoprazole", "Omeprazole", "Ranitidine", "Ondansetron",
  "Domperidone", "Dicyclomine", "Cetirizine", "Levocetirizine", "Montelukast", "Salbutamol", "Amoxicillin",
  "Azithromycin", "Cefixime", "Metronidazole", "Albendazole", "Metformin", "Glimepiride", "Amlodipine",
  "Telmisartan", "Atorvastatin", "ORS", "Calcium", "Vitamin D3", "Iron and Folic Acid", "Multivitamin",
];

const PATTERNS: Array<{ code: string; pattern: string; label: string }> = [
  { code: "od", pattern: "1-0-0", label: "Once" },
  { code: "bd", pattern: "1-0-1", label: "Twice" },
  { code: "tds", pattern: "1-1-1", label: "Thrice" },
  { code: "qid", pattern: "1-1-1-1", label: "4 times" },
  { code: "at_night", pattern: "0-0-1", label: "Night" },
];

const TIMINGS = [
  { value: "after_food", label: "After food" },
  { value: "before_food", label: "Before food" },
  { value: "with_food", label: "With food" },
  { value: "empty_stomach", label: "Empty stomach" },
  { value: "", label: "Any time" },
];

const FORMS = ["tablet", "capsule", "syrup", "drops", "injection", "cream", "ointment"];
const COUNTS = [
  { value: "half", label: "½" },
  { value: "1", label: "1" },
  { value: "1.5", label: "1½" },
  { value: "2", label: "2" },
  { value: "5ml", label: "5 ml" },
  { value: "10ml", label: "10 ml" },
];
const FOLLOW_UPS = [3, 5, 7, 14, 30];

function emptyItem(): RxItem {
  return {
    medicine: "",
    strength: "",
    dose_count: "1",
    form: "tablet",
    frequency: "bd",
    timing: "after_food",
    duration_days: 5,
    duration_weeks: null,
    parse_error: false,
    original_line: "",
  };
}

function useDebounced<T>(value: T, ms: number): T {
  const [v, setV] = useState(value);
  useEffect(() => {
    const t = window.setTimeout(() => setV(value), ms);
    return () => window.clearTimeout(t);
  }, [value, ms]);
  return v;
}

export function PrescribePanel({
  sessionId,
  patientName,
  patientLanguage = "hi",
  onSent,
}: {
  sessionId: number;
  patientName: string;
  patientLanguage?: PatientLang;
  onSent: () => void;
}) {
  const rl = rxLang(patientLanguage);
  const langName = rl === "pa" ? "Punjabi" : "Hindi";
  const queryClient = useQueryClient();
  const [items, setItems] = useState<RxItem[]>([emptyItem()]);
  const [advice, setAdvice] = useState<string[]>([]);
  const [customAdvice, setCustomAdvice] = useState("");
  const [followUp, setFollowUp] = useState<number | null>(null);
  const [notes, setNotes] = useState("");
  const [dictation, setDictation] = useState("");
  const [error, setError] = useState<string | null>(null);

  const { data: adviceOptions = [] } = useQuery<AdviceItem[]>({
    queryKey: ["advice-templates"],
    queryFn: () => api.get<AdviceItem[]>("/doctor/advice-templates"),
    staleTime: Infinity,
  });

  const named = items.filter((i) => i.medicine.trim());
  const debounced = useDebounced(named, 350);
  const { data: preview = [] } = useQuery<RxLine[]>({
    queryKey: ["rx-preview", JSON.stringify(debounced)],
    queryFn: () => api.post<RxLine[]>("/doctor/rx/preview", { items: debounced }),
    enabled: debounced.length > 0,
    placeholderData: (prev) => prev,
  });

  const mic = useDictation("en", (t) => setDictation((prev) => (prev.trim() ? `${prev.trim()}. ${t}` : t)));

  const parse = useMutation({
    mutationFn: (text: string) => api.post<RxParseResponse>(`/sessions/${sessionId}/rx`, { dictation_en: text }),
    onSuccess: (res) => {
      setItems((prev) => [...prev.filter((i) => i.medicine.trim()), ...res.items]);
      setDictation("");
      setError(null);
    },
    onError: (e: Error) => setError(e.message),
  });

  const send = useMutation({
    mutationFn: () =>
      api.post(`/sessions/${sessionId}/rx/approve`, {
        items: named,
        advice_codes: advice,
        custom_advice_en: customAdvice.trim() || undefined,
        follow_up_days: followUp,
        notes_en: notes,
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["history", String(sessionId)] });
      void queryClient.invalidateQueries({ queryKey: ["queue"] });
      void queryClient.invalidateQueries({ queryKey: ["stats"] });
      onSent();
    },
    onError: (e: Error) => setError(e.message),
  });

  const update = (idx: number, patch: Partial<RxItem>) =>
    setItems((prev) => prev.map((it, i) => (i === idx ? { ...it, ...patch, parse_error: false } : it)));

  return (
    <div className="flex flex-col gap-6">
      {/* Dictation */}
      <section>
        <label htmlFor="rx-dictate" className="text-[14px] font-semibold text-ink-muted">
          Dictate or paste, then fill the rows
        </label>
        <div className="mt-2 flex gap-2">
          <textarea
            id="rx-dictate"
            rows={2}
            value={dictation}
            onChange={(e) => setDictation(e.target.value)}
            placeholder="Paracetamol 500 one tablet three times a day after food for 3 days"
            className="field min-h-[72px] flex-1 resize-none text-[15px]"
          />
          <button
            type="button"
            onClick={mic.toggle}
            disabled={!mic.supported || mic.transcribing}
            aria-label={mic.listening ? "Stop dictation" : "Dictate in English"}
            className={cn(
              "flex w-12 shrink-0 items-center justify-center rounded-xl text-white disabled:opacity-40",
              mic.listening ? "bg-alert" : "bg-stamp hover:bg-stamp-deep"
            )}
          >
            {mic.transcribing ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : mic.listening ? (
              <Square className="h-4 w-4" />
            ) : (
              <Mic className="h-5 w-5" />
            )}
          </button>
        </div>
        <VoiceOffNote className="mt-1 text-[13px]" />
        <Button
          variant="outline"
          size="sm"
          className="mt-2"
          disabled={!dictation.trim() || parse.isPending}
          onClick={() => parse.mutate(dictation.trim())}
        >
          {parse.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Wand2 className="h-4 w-4" />}
          Fill rows from dictation
        </Button>
      </section>

      {/* Medicine rows */}
      <section className="flex flex-col gap-3">
        <h3 className="text-[14px] font-semibold text-ink-muted">Medicines</h3>
        <datalist id="common-medicines">
          {COMMON_MEDICINES.map((m) => (
            <option key={m} value={m} />
          ))}
        </datalist>
        {items.map((it, idx) => (
          <div
            key={idx}
            className={cn("rounded-2xl border bg-paper p-3.5", it.parse_error ? "border-alert/50" : "border-line")}
          >
            {it.parse_error && (
              <p className="mb-2 text-[13px] font-semibold text-alert">Couldn't read this line. Fix the name.</p>
            )}
            <div className="flex gap-2">
              <input
                list="common-medicines"
                value={it.medicine}
                onChange={(e) => update(idx, { medicine: e.target.value })}
                placeholder="Medicine"
                aria-label={`Medicine ${idx + 1} name`}
                className="field h-10 min-w-0 flex-1 px-3 py-1.5 text-[15px] font-semibold"
              />
              <input
                value={it.strength}
                onChange={(e) => update(idx, { strength: e.target.value })}
                placeholder="500 mg"
                aria-label={`Medicine ${idx + 1} strength`}
                className="field h-10 w-24 px-3 py-1.5 text-[15px]"
              />
              <button
                type="button"
                onClick={() => setItems((prev) => (prev.length > 1 ? prev.filter((_, i) => i !== idx) : [emptyItem()]))}
                aria-label={`Remove medicine ${idx + 1}`}
                className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl text-ink-faint hover:bg-alert-soft hover:text-alert"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>

            <div className="mt-2.5 flex flex-wrap gap-1.5" role="radiogroup" aria-label="Dose pattern">
              {PATTERNS.map((p) => (
                <button
                  key={p.code}
                  type="button"
                  role="radio"
                  aria-checked={it.frequency === p.code}
                  onClick={() => update(idx, { frequency: p.code })}
                  title={p.label}
                  className={cn(
                    "tabular rounded-lg border px-2.5 py-1 text-[14px] font-bold",
                    it.frequency === p.code
                      ? "border-stamp bg-stamp text-white"
                      : "border-line text-ink-muted hover:border-stamp/40 hover:text-ink"
                  )}
                >
                  {p.pattern}
                </button>
              ))}
            </div>

            <div className="mt-2.5 grid grid-cols-[auto_1fr_1fr_auto] items-center gap-2 text-[14px]">
              <select
                value={it.dose_count}
                onChange={(e) => update(idx, { dose_count: e.target.value })}
                aria-label="How many each time"
                className="field h-9 w-[68px] px-2 py-1 text-[14px]"
              >
                {COUNTS.map((c) => (
                  <option key={c.value} value={c.value}>{c.label}</option>
                ))}
              </select>
              <select
                value={it.form}
                onChange={(e) => update(idx, { form: e.target.value })}
                aria-label="Form"
                className="field h-9 px-2 py-1 text-[14px] capitalize"
              >
                {FORMS.map((f) => (
                  <option key={f} value={f}>{f}</option>
                ))}
              </select>
              <select
                value={it.timing}
                onChange={(e) => update(idx, { timing: e.target.value })}
                aria-label="When"
                className="field h-9 px-2 py-1 text-[14px]"
              >
                {TIMINGS.map((t) => (
                  <option key={t.value} value={t.value}>{t.label}</option>
                ))}
              </select>
              <label className="flex items-center gap-1.5 text-ink-muted">
                <input
                  type="number"
                  min={1}
                  max={365}
                  value={it.duration_days ?? ""}
                  onChange={(e) =>
                    update(idx, { duration_days: e.target.value ? Number(e.target.value) : null, duration_weeks: null })
                  }
                  aria-label="Days"
                  className="field tabular h-9 w-16 px-2 py-1 text-center text-[14px]"
                />
                days
              </label>
            </div>
          </div>
        ))}
        <Button variant="ghost" size="sm" className="w-fit" onClick={() => setItems((p) => [...p, emptyItem()])}>
          <Plus className="h-4 w-4" /> Add medicine
        </Button>
      </section>

      {/* Advice */}
      <section>
        <h3 className="text-[14px] font-semibold text-ink-muted">Advice (sent to patient in {langName})</h3>
        <div className="mt-2 flex flex-wrap gap-1.5">
          {adviceOptions.map((a) => {
            const on = advice.includes(a.code);
            return (
              <button
                key={a.code}
                type="button"
                aria-pressed={on}
                title={adviceText(a, rl)}
                onClick={() => setAdvice((prev) => (on ? prev.filter((c) => c !== a.code) : [...prev, a.code]))}
                className={cn(
                  "rounded-full border px-3 py-1 text-[14px] font-semibold",
                  on ? "border-done bg-done-soft text-done" : "border-line text-ink-muted hover:text-ink"
                )}
              >
                {a.en}
              </button>
            );
          })}
        </div>
        <label htmlFor="custom-advice" className="mt-3 block text-[14px] font-semibold text-ink-muted">
          Or write your own advice
        </label>
        <textarea
          id="custom-advice"
          value={customAdvice}
          onChange={(e) => setCustomAdvice(e.target.value)}
          placeholder="Rest for 2 days, avoid heavy lifting..."
          rows={2}
          className="field mt-2 resize-none text-[14px]"
        />
      </section>

      <section className="grid gap-4 sm:grid-cols-[auto_1fr]">
        <div>
          <h3 className="text-[14px] font-semibold text-ink-muted">Come back after</h3>
          <div className="mt-2 flex gap-1.5">
            {FOLLOW_UPS.map((d) => (
              <button
                key={d}
                type="button"
                aria-pressed={followUp === d}
                onClick={() => setFollowUp(followUp === d ? null : d)}
                className={cn(
                  "tabular h-9 min-w-9 rounded-lg border px-2 text-[14px] font-bold",
                  followUp === d ? "border-stamp bg-stamp text-white" : "border-line text-ink-muted hover:text-ink"
                )}
              >
                {d}d
              </button>
            ))}
          </div>
        </div>
        <div>
          <label htmlFor="rx-notes" className="text-[14px] font-semibold text-ink-muted">
            Note on the slip <span className="font-normal text-ink-faint">(English, optional)</span>
          </label>
          <input
            id="rx-notes"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Check BP at next visit"
            className="field mt-2 h-9 px-3 py-1 text-[14px]"
          />
        </div>
      </section>

      {/* What the patient will hear */}
      {named.length > 0 && preview.length > 0 && (
        <section className="rounded-2xl border border-line bg-canvas p-4">
          <h3 className="text-[14px] font-semibold text-ink-muted">What {patientName} will hear, in {langName}</h3>
          <ol className="mt-3 flex flex-col gap-3">
            {preview.map((p, i) => (
              <li key={i} className="flex items-start gap-3">
                <span className="mt-0.5 flex shrink-0 gap-0.5" aria-label="Morning, afternoon, night">
                  {[Sunrise, Sun, Moon].map((Icon, k) => {
                    const on = [p.slots.morning, p.slots.afternoon, p.slots.night][k];
                    return (
                      <span
                        key={k}
                        className={cn(
                          "flex h-6 w-6 items-center justify-center rounded-md",
                          on ? "bg-stamp text-white" : "bg-paper text-ink-faint/60"
                        )}
                      >
                        <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                      </span>
                    );
                  })}
                </span>
                <span lang={rl} className="text-[15px] leading-snug text-ink">{explainText(p, rl)}</span>
              </li>
            ))}
          </ol>
        </section>
      )}

      {error && (
        <p role="alert" className="rounded-xl bg-alert-soft px-4 py-3 text-[15px] font-semibold text-alert">
          {error}
        </p>
      )}

      <Button
        variant="done"
        size="lg"
        disabled={send.isPending || (named.length === 0 && advice.length === 0)}
        onClick={() => send.mutate()}
        className="w-full"
      >
        {send.isPending ? <Loader2 className="h-5 w-5 animate-spin" /> : <Send className="h-5 w-5" />}
        Send to {patientName}
      </Button>
      <p className="-mt-3 text-center text-[13px] text-ink-faint">
        The patient hears it in {langName} and can download the PDF slip. This ends the visit.
      </p>
    </div>
  );
}
