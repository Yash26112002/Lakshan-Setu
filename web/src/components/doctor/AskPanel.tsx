import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2, Mic, Send, Square, Undo2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import type { ConfigResponse, ConsultQuestion, QuestionTemplate } from "@/lib/types";
import { cn } from "@/lib/utils";
import { useDictation } from "@/lib/voice/useDictation";

export function AskPanel({
  sessionId,
  patientName,
  openQuestion,
  askedTemplateTexts,
}: {
  sessionId: number;
  patientName: string;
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

  const dictation = useDictation("hi-IN", (t) => setTextHi((prev) => (prev ? `${prev} ${t}` : t)));
  const busy = ask.isPending || !!openQuestion;

  return (
    <div className="flex flex-col gap-6">
      {openQuestion ? (
        <div className="rounded-2xl border-2 border-marigold bg-marigold-soft p-4">
          <p className="flex items-center gap-2 text-[14px] font-semibold text-marigold-deep">
            <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
            On {patientName}'s screen, waiting for the answer
          </p>
          <p className="mt-2 text-[17px] font-semibold text-ink">{openQuestion.text_en || openQuestion.text_hi}</p>
          {openQuestion.text_en && (
            <p lang="hi" className="text-[16px] text-ink-muted">{openQuestion.text_hi}</p>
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
        <p className="text-[15px] text-ink-muted">
          Pick a question. It appears on the patient's screen and is read aloud in Hindi; one at a time.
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
          <div className="flex gap-2">
            <textarea
              lang="hi"
              rows={2}
              value={dictation.listening && dictation.interim ? `${textHi} ${dictation.interim}` : textHi}
              onChange={(e) => setTextHi(e.target.value)}
              placeholder="हिंदी में लिखिए या बोलिए, जैसे: खाने के बाद दर्द बढ़ता है?"
              aria-label="Question in Hindi"
              className="field min-h-[72px] flex-1 resize-none text-[16px]"
            />
            {dictation.supported && (
              <button
                type="button"
                onClick={dictation.toggle}
                aria-label={dictation.listening ? "Stop dictation" : "Speak the question in Hindi"}
                title="Speak in Hindi"
                className={cn(
                  "flex w-12 shrink-0 items-center justify-center rounded-xl text-white",
                  dictation.listening ? "bg-alert" : "bg-stamp hover:bg-stamp-deep"
                )}
              >
                {dictation.listening ? <Square className="h-4 w-4" /> : <Mic className="h-5 w-5" />}
              </button>
            )}
          </div>
          {config?.translate ? (
            <input
              value={textEn}
              onChange={(e) => setTextEn(e.target.value)}
              placeholder="…or write it in English, we translate it"
              aria-label="Question in English"
              className="field text-[15px]"
            />
          ) : (
            <p className="text-[13px] text-ink-faint">
              Writing in English needs a Sarvam key for translation. Without one, write or speak in Hindi.
            </p>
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
