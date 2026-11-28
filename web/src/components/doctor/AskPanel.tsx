import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2, Mic, Send, Square, Undo2 } from "lucide-react";
import { LanguageBadge } from "@/components/doctor/LanguageBadge";
import { VoiceOffNote } from "@/components/VoiceOffNote";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import type { ConfigResponse, ConsultQuestion, PatientLang, QuestionTemplate } from "@/lib/types";
import { cn } from "@/lib/utils";
import { useDictation } from "@/lib/voice/useDictation";

export function AskPanel({
  sessionId,
  patientName,
  patientLanguage,
  openQuestion,
  askedTemplateTexts,
}: {
  sessionId: number;
  patientName: string;
  patientLanguage: PatientLang;
  openQuestion: ConsultQuestion | null;
  askedTemplateTexts: Set<string>;
}) {
  const queryClient = useQueryClient();
  const [kind, setKind] = useState<"yes_no" | "free">("yes_no");
  const [textHi, setTextHi] = useState("");
  const [textEn, setTextEn] = useState("");
  const [error, setError] = useState<string | null>(null);

  const { data: templates = [] } = useQuery<QuestionTemplate[]>({
    queryKey: ["question-templates"],
    queryFn: () => api.get<QuestionTemplate[]>("/doctor/question-templates"),
    staleTime: Infinity,
  });
  const { data: config } = useQuery<ConfigResponse>({
    queryKey: ["config"],
    queryFn: () => api.get<ConfigResponse>("/config"),
    staleTime: 60_000,
  });

  const groups = useMemo(() => {
    const out = new Map<string, QuestionTemplate[]>();
    templates.forEach((t) => out.set(t.group, [...(out.get(t.group) ?? []), t]));
    return [...out.entries()];
  }, [templates]);

  const refresh = () => {
    void queryClient.invalidateQueries({ queryKey: ["history", String(sessionId)] });
    void queryClient.invalidateQueries({ queryKey: ["queue"] });
  };

  const ask = useMutation({
    mutationFn: (body: Record<string, unknown>) => api.post<ConsultQuestion>(`/doctor/sessions/${sessionId}/questions`, body),
    onSuccess: () => {
      setTextHi("");
      setTextEn("");
      setError(null);
      refresh();
    },
    onError: (e: Error) => setError(e.message),
  });

  const withdraw = useMutation({
    mutationFn: (qid: number) => api.del(`/doctor/sessions/${sessionId}/questions/${qid}`),
    onSuccess: refresh,
  });

  // The doctor dictates in English; the server translates it for the patient.
  const dictation = useDictation("en", (t) => setTextEn((prev) => (prev ? `${prev} ${t}` : t)));
  const openText =
    patientLanguage === "pa" && openQuestion?.text_pa ? openQuestion.text_pa : openQuestion?.text_hi ?? "";
  const openLang = patientLanguage === "pa" && openQuestion?.text_pa ? "pa" : "hi";
  const busy = ask.isPending || !!openQuestion;

  return (
    <div className="flex flex-col gap-6">
      {openQuestion ? (
        <div className="rounded-2xl border-2 border-marigold bg-marigold-soft p-4">
          <p className="flex items-center gap-2 text-[14px] font-semibold text-marigold-deep">
            <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
            On {patientName}'s screen, waiting for the answer
          </p>
          <p className="mt-2 text-[17px] font-semibold text-ink">{openQuestion.text_en || openText}</p>
          {openQuestion.text_en && (
            <p lang={openLang} className="text-[16px] text-ink-muted">{openText}</p>
          )}
          <Button
            variant="ghost"
            size="sm"
            className="mt-2 -ml-2"
            onClick={() => withdraw.mutate(openQuestion.id)}
            disabled={withdraw.isPending}
          >
            <Undo2 className="h-4 w-4" aria-hidden="true" /> Withdraw question
          </Button>
        </div>
      ) : (
        <p className="flex flex-wrap items-center gap-2 text-[15px] text-ink-muted">
          Pick a question. It appears on the patient's screen and is read aloud in {patientLanguage === "pa" ? "Punjabi" : "Hindi"}; one at a time.
          <LanguageBadge language={patientLanguage} />
        </p>
      )}

      {groups.map(([group, items]) => (
        <section key={group}>
          <h3 className="mb-2 text-[14px] font-semibold text-ink-muted">{group}</h3>
          <div className="flex flex-col gap-1.5">
            {items.map((t) => {
              const asked = askedTemplateTexts.has(t.hi);
              return (
                <button
                  key={t.id}
                  type="button"
                  disabled={busy}
                  onClick={() => ask.mutate({ template_id: t.id })}
                  className={cn(
                    "rounded-xl border border-line bg-paper px-3.5 py-2.5 text-left transition-colors hover:border-stamp/50 hover:bg-stamp-soft/40 disabled:cursor-not-allowed disabled:opacity-50",
                    asked && "border-dashed"
                  )}
                >
                  <span className="flex items-center justify-between gap-2">
                    <span className="text-[15px] font-semibold text-ink">{t.en}</span>
                    {asked && <span className="shrink-0 text-[12px] text-ink-faint">asked</span>}
                  </span>
                  <span lang="hi" className="block text-[14px] text-ink-muted">{t.hi}</span>
                </button>
              );
            })}
          </div>
        </section>
      ))}

      <section className="rounded-2xl border border-line bg-canvas p-4">
        <h3 className="text-[15px] font-bold text-ink">Your own question</h3>
        <form
          className="mt-3 flex flex-col gap-3"
          onSubmit={(e) => {
            e.preventDefault();
            ask.mutate({ text_hi: textHi.trim() || undefined, text_en: textEn.trim() || undefined, kind });
          }}
        >
          <textarea
            lang="hi"
            rows={2}
            value={textHi}
            onChange={(e) => setTextHi(e.target.value)}
            placeholder="हिंदी में लिखिए, जैसे: खाने के बाद दर्द बढ़ता है?"
            aria-label="Question in Hindi"
            className="field min-h-[72px] resize-none text-[16px]"
          />
          <div className="flex gap-2">
            <input
              value={textEn}
              onChange={(e) => setTextEn(e.target.value)}
              disabled={!config?.translate}
              placeholder="…or write or speak it in English, we translate it"
              aria-label="Question in English"
              className="field flex-1 text-[15px] disabled:opacity-60"
            />
            <button
              type="button"
              onClick={dictation.toggle}
              disabled={!dictation.supported || dictation.transcribing}
              aria-label={dictation.listening ? "Stop dictation" : "Speak the question in English"}
              title="Speak in English"
              className={cn(
                "flex w-12 shrink-0 items-center justify-center rounded-xl text-white disabled:opacity-40",
                dictation.listening ? "bg-alert" : "bg-stamp hover:bg-stamp-deep"
              )}
            >
              {dictation.transcribing ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : dictation.listening ? (
                <Square className="h-4 w-4" />
              ) : (
                <Mic className="h-5 w-5" />
              )}
            </button>
          </div>
          <VoiceOffNote className="-mt-1 text-[13px]" />
          {!config?.translate && (
            <p className="text-[13px] text-ink-faint">English questions also need a Sarvam key. Write the question in Hindi instead.</p>
          )}
          <div className="flex items-center justify-between gap-3">
            <div role="radiogroup" aria-label="How the patient answers" className="inline-flex rounded-xl border border-line bg-paper p-1 text-[14px] font-semibold">
              {(
                [
                  ["yes_no", "Yes / No buttons"],
                  ["free", "Spoken answer"],
                ] as const
              ).map(([k, label]) => (
                <button
                  key={k}
                  type="button"
                  role="radio"
                  aria-checked={kind === k}
                  onClick={() => setKind(k)}
                  className={cn("rounded-lg px-3 py-1.5", kind === k ? "bg-stamp text-white" : "text-ink-muted hover:text-ink")}
                >
                  {label}
                </button>
              ))}
            </div>
            <Button type="submit" disabled={busy || (!textHi.trim() && !textEn.trim())}>
              {ask.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
              Ask
            </Button>
          </div>
        </form>
      </section>

      {error && (
        <p role="alert" className="rounded-xl bg-alert-soft px-4 py-3 text-[15px] font-semibold text-alert">
          {error}
        </p>
      )}
    </div>
  );
}
