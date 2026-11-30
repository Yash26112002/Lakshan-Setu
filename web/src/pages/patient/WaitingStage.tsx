import { useState } from "react";
import { Check, Loader2, MessageSquarePlus, Stethoscope } from "lucide-react";
import { Avatar } from "@/components/Avatar";
import { VoiceAnswer } from "@/components/patient/VoiceAnswer";
import { Button } from "@/components/ui/button";
import { En, useEn, useLanguage, useT } from "@/i18n";
import { api } from "@/lib/api";
import type { FinishResponse, PatientState } from "@/lib/types";

/** Something the patient added. It stays on the kiosk until they press "send to doctor". */
type KeptLine = { text: string; source: string; english_gist?: string };

export function WaitingStage({ state, onRefresh }: { state: PatientState; onRefresh: () => void }) {
  const t = useT();
  const en = useEn();
  const { htmlLang } = useLanguage();
  const [adding, setAdding] = useState(false);
  const [kept, setKept] = useState<KeptLine[]>([]);
  const [sending, setSending] = useState(false);
  const [sendFailed, setSendFailed] = useState(false);
  const [sent, setSent] = useState<string[]>([]);
  const reading = state.status === "in_consult";

  const title = reading
    ? t.waiting.reading
    : state.queue_ahead > 0
      ? t.waiting.ahead(state.queue_ahead)
      : t.waiting.next;
  const titleEn = reading
    ? en.waiting.reading
    : state.queue_ahead > 0
      ? en.waiting.ahead(state.queue_ahead)
      : en.waiting.next;

  const keep = (text: string, source: string, englishGist?: string) =>
    setKept((k) => [...k, { text, source, english_gist: englishGist }]);

  const sendToDoctor = async () => {
    setSending(true);
    setSendFailed(false);
    try {
      await api.post<FinishResponse>(`/sessions/${state.id}/finish`, { lines: kept });
      setSent((s) => [...s, ...kept.map((l) => l.text)]);
      setKept([]);
      setAdding(false);
      onRefresh();
    } catch {
      setSendFailed(true); // what they said is still here: pressing the button again sends it
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="flex flex-col gap-6">
      <section className="overflow-hidden rounded-[28px] border border-line bg-paper shadow-slip">
        <div className="flex flex-col items-center px-6 pb-9 pt-10 text-center">
          <div className="relative flex h-36 w-36 items-center justify-center">
            <span aria-hidden="true" className="absolute inset-4 rounded-full bg-stamp/20 animate-ring-out" />
            <span
              aria-hidden="true"
              className="absolute inset-4 rounded-full bg-stamp/15 animate-ring-out [animation-delay:1.3s]"
            />
            <span className="relative flex h-24 w-24 items-center justify-center rounded-full bg-stamp text-white">
              <Stethoscope className="h-11 w-11" aria-hidden="true" />
            </span>
          </div>

          <h1 lang={htmlLang} className="mt-6 font-display text-[34px] leading-tight text-ink sm:text-[40px]" aria-live="polite">
            {title}
            <En className="font-sans">{titleEn}</En>
          </h1>
          {reading && state.doctor && (
            <p className="mt-3 inline-flex items-center gap-2.5 text-[18px] text-ink-muted">
              <Avatar name={state.doctor.name} className="h-8 w-8 text-[12px]" />
              <span>
                <span className="font-semibold text-ink">{state.doctor.name}</span>
                {state.doctor.specialty ? `, ${state.doctor.specialty}` : ""}
              </span>
            </p>
          )}
          <p lang={htmlLang} className="mt-4 max-w-[32rem] text-[20px] leading-relaxed text-ink-muted">
            {t.waiting.body}
            <En>{en.waiting.body}</En>
          </p>
        </div>

        <div className="flex items-center justify-center gap-3 border-t border-dashed border-line bg-canvas py-4">
          <span className="text-center text-[17px] text-ink-muted">
            <span lang={htmlLang}>{t.waiting.yourNumber}</span>
            <En size="sm" className="mt-0">{en.waiting.yourNumber}</En>
          </span>
          <span className="tabular text-[32px] font-bold leading-none text-ink">#{state.token_no}</span>
        </div>
      </section>

      {state.symptoms.length > 0 && (
        <section className="rounded-[22px] border border-line bg-paper px-6 py-5">
          <h2 lang={htmlLang} className="text-[17px] font-semibold text-ink-muted">
            {t.waiting.toldDoctor}
            <En className="font-normal">{en.waiting.toldDoctor}</En>
          </h2>
          <ul className="mt-3 flex flex-wrap gap-2">
            {state.symptoms.map((s, i) => (
              <li key={i} className="inline-flex items-center gap-2 rounded-full bg-canvas px-3.5 py-1.5 text-[17px]">
                <span className="hl">{s.patient_words}</span>
                <span className="font-semibold text-stamp">{s.label_en.replace(/\?$/, "")}</span>
              </li>
            ))}
            {sent.map((t, i) => (
              <li key={`more-${i}`} className="rounded-full bg-canvas px-3.5 py-1.5 text-[17px] text-ink">
                {t}
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="rounded-[22px] border border-line bg-paper px-6 py-5">
        {adding ? (
          <div className="flex flex-col gap-5">
            <VoiceAnswer
              autoStart
              disabled={sending}
              label={t.waiting.addMorePrompt}
              labelEn={en.waiting.addMorePrompt}
              onSubmit={keep}
            />
            {kept.length > 0 && (
              <div className="flex flex-col gap-3 border-t border-line pt-4">
                <ul lang={htmlLang} className="flex flex-col gap-1.5 text-[22px] leading-snug text-ink">
                  {kept.map((l, i) => (
                    <li key={i}>{l.text}</li>
                  ))}
                </ul>
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <p lang={htmlLang} className="text-[16px] font-semibold text-marigold-deep">
                    {sendFailed ? t.record.sendError : t.record.notSentYet}
                    <En className="font-normal">{sendFailed ? en.record.sendError : en.record.notSentYet}</En>
                  </p>
                  <Button type="button" variant="done" size="xl" disabled={sending} onClick={() => void sendToDoctor()}>
                    {sending ? <Loader2 className="h-6 w-6 animate-spin" aria-hidden="true" /> : <Check className="h-6 w-6" aria-hidden="true" />}
                    <span className="flex flex-col items-start leading-tight">
                      <span lang={htmlLang}>{t.record.sendToDoctor}</span>
                      <En size="sm" onDark className="mt-0.5">{en.record.sendToDoctor}</En>
                    </span>
                  </Button>
                </div>
              </div>
            )}
          </div>
        ) : (
          <button
            type="button"
            onClick={() => setAdding(true)}
            className="flex w-full items-center justify-center gap-3 rounded-xl py-2 text-[20px] font-semibold text-stamp hover:bg-stamp-soft/50"
          >
            <MessageSquarePlus className="h-6 w-6 shrink-0" aria-hidden="true" />
            <span className="text-left leading-tight">
              <span lang={htmlLang}>{t.waiting.addMore}</span>
              <En size="sm">{en.waiting.addMore}</En>
            </span>
          </button>
        )}
      </section>
    </div>
  );
}
