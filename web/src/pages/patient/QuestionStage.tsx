import { useCallback, useEffect, useRef, useState } from "react";
import {
  Activity,
  Calendar,
  Check,
  Droplets,
  Eraser,
  HeartPulse,
  Loader2,
  RotateCw,
  Sun,
  Volume2,
  X,
  type LucideIcon,
} from "lucide-react";
import { Avatar } from "@/components/Avatar";
import { VoiceAnswer } from "@/components/patient/VoiceAnswer";
import { Button } from "@/components/ui/button";
import { En, htmlLangFor, useEn, useLanguage, useT } from "@/i18n";
import { api } from "@/lib/api";
import type { ConsultQuestion, PatientLang, PatientState, QuestionOption } from "@/lib/types";
import { cn } from "@/lib/utils";
import type { Speaker } from "./PatientApp";

const OPTION_ICONS: Record<string, LucideIcon> = {
  check: Check,
  x: X,
  sun: Sun,
  calendar: Calendar,
  activity: Activity,
  "rotate-cw": RotateCw,
  "heart-pulse": HeartPulse,
  droplets: Droplets,
};

function optionLabel(option: QuestionOption, lang: PatientLang): string {
  if (lang === "pa" && option.label_pa) return option.label_pa;
  if (lang === "mr" && option.label_mr) return option.label_mr;
  return option.label_hi;
}

/** The doctor's question in the patient's language. Punjabi and Marathi patients get their own text
 *  when the server has one; otherwise they get the Hindi text, read with the Hindi voice. */
function questionText(question: ConsultQuestion, lang: PatientLang): { text: string; spokenLang: PatientLang } {
  if (lang === "pa" && question.text_pa) return { text: question.text_pa, spokenLang: "pa" };
  if (lang === "mr" && question.text_mr) return { text: question.text_mr, spokenLang: "mr" };
  return { text: question.text_hi, spokenLang: lang === "pa" || lang === "mr" ? "hi" : lang };
}

export function QuestionStage({
  state,
  question,
  speaker,
  onAnswered,
}: {
  state: PatientState;
  question: ConsultQuestion;
  speaker: Speaker;
  onAnswered: () => void;
}) {
  const t = useT();
  const en = useEn();
  const { lang, htmlLang } = useLanguage();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [readyToListen, setReadyToListen] = useState(false);
  const { text, spokenLang } = questionText(question, lang);

  // Read each new question aloud once, then open the mic for the answer.
  const spokenFor = useRef<number | null>(null);
  useEffect(() => {
    if (spokenFor.current === question.id) return;
    spokenFor.current = question.id;
    setReadyToListen(false);
    void (async () => {
      await speaker.say(t.question.asking);
      await speaker.say(text, spokenLang);
      setReadyToListen(true);
    })();
  }, [question.id, text, spokenLang, speaker, t]);

  // The answer stays on the kiosk until the patient presses "send to doctor": a tapped option, or what they said or
  // typed (several pieces add up). The two replace each other, so only one kind of answer is ever sent.
  const [chosen, setChosen] = useState<string | null>(null);
  const [draft, setDraft] = useState<{ text: string; source: "sarvam" | "typed" } | null>(null);
  const ready = chosen !== null || !!draft?.text.trim();
  // Said once per question, the first time there is an answer to send: the patient may not read the screen.
  const cued = useRef(false);
  const cueSend = () => {
    if (cued.current) return;
    cued.current = true;
    void speaker.say(t.question.pressSend);
  };

  // One answer per question: a second press must not send it twice.
  const answeredFor = useRef<number | null>(null);
  const send = useCallback(
    async (body: { text: string; source: string } | { code: string }) => {
      if (answeredFor.current === question.id) return;
      answeredFor.current = question.id;
      setBusy(true);
      setError(null);
      try {
        await api.post(`/sessions/${state.id}/questions/${question.id}/answer`, body);
        void speaker.say(t.question.sentThanks);
        onAnswered();
      } catch {
        answeredFor.current = null; // let the patient try again
        setError(t.question.sendError);
      } finally {
        setBusy(false);
      }
    },
    [onAnswered, question.id, speaker, state.id, t]
  );

  const doctorName = state.doctor?.name ?? t.question.defaultDoctor;
  // Yes/No and ready-made choice questions get big buttons; the patient can still speak or type.
  const options = question.options;
  const optionLang: PatientLang = lang === "pa" || lang === "mr" ? lang : "hi";

  return (
    <section className="overflow-hidden rounded-[28px] border-2 border-marigold bg-paper shadow-lift" aria-live="assertive">
      <div className="flex items-center justify-between gap-4 bg-marigold-soft px-7 py-4">
        <p className="inline-flex items-center gap-3 text-[18px] font-semibold text-ink">
          <Avatar name={doctorName} className="h-10 w-10 text-[14px]" />
          <span>
            <span lang={htmlLang} className="block leading-tight">{t.question.header(doctorName)}</span>
            <En size="sm" className="mt-0 font-medium text-ink-muted">{en.question.header(doctorName)}</En>
          </span>
        </p>
        <Button variant="outline" onClick={() => void speaker.say(text, spokenLang)}>
          <Volume2 className="h-5 w-5" aria-hidden="true" />
          <span lang={htmlLang}>{t.question.hearAgain}</span>
        </Button>
      </div>

      <div className="flex flex-col gap-8 px-7 pb-9 pt-7">
        <h1 lang={htmlLangFor(spokenLang)} className="font-display text-[36px] leading-snug text-ink sm:text-[44px]">
          {text}
          {/* The doctor's own words, exactly as written in the doctor's screen. */}
          <En className="font-sans text-[18px]">{question.text_en}</En>
        </h1>

        <div>
          {busy ? (
            <p className="flex items-center justify-center gap-3 text-[20px] text-ink-muted">
              <Loader2 className="h-6 w-6 animate-spin" aria-hidden="true" />
              <span className="text-center">
                <span lang={htmlLang}>{t.question.sending}</span>
                <En size="sm">{en.question.sending}</En>
              </span>
            </p>
          ) : (
            <div className="flex flex-col gap-8">
              {options.length > 0 && (
                <div
                  role="group"
                  aria-label={t.question.chooseAnswer}
                  className={cn("grid gap-3", options.length === 2 ? "grid-cols-2" : "grid-cols-1 sm:grid-cols-2")}
                >
                  {options.map((o) => {
                    const Icon = OPTION_ICONS[o.icon];
                    const on = chosen === o.code;
                    return (
                      <button
                        key={o.code}
                        type="button"
                        aria-pressed={on}
                        onClick={() => {
                          setChosen(on ? null : o.code);
                          setDraft(null);
                          cueSend();
                        }}
                        className={cn(
                          "flex min-h-[88px] items-center justify-center gap-3 rounded-2xl border-2 px-5 py-4 text-[28px] font-semibold text-ink transition-colors",
                          on ? "border-stamp bg-stamp-soft" : "border-line bg-paper hover:border-stamp/40 hover:bg-stamp-soft/40"
                        )}
                      >
                        {Icon && <Icon className="h-8 w-8 shrink-0 text-stamp" aria-hidden="true" />}
                        <span className="flex flex-col items-start leading-tight">
                          <span lang={htmlLangFor(optionLang)}>{optionLabel(o, optionLang)}</span>
                          {o.label_en && <En size="sm" className="mt-0.5 font-medium">{o.label_en}</En>}
                        </span>
                      </button>
                    );
                  })}
                </div>
              )}
              <VoiceAnswer
                key={`${question.id}-${readyToListen}`}
                big={options.length === 0}
                autoStart={readyToListen}
                label={options.length > 0 ? t.question.orSpeak : t.question.answerLabel}
                labelEn={options.length > 0 ? en.question.orSpeak : en.question.answerLabel}
                onSubmit={(answer, source) => {
                  setChosen(null);
                  setDraft((d) => ({ text: d?.text ? `${d.text} ${answer}` : answer, source }));
                  cueSend();
                }}
              />
              {draft && (
                <div className="rounded-2xl border border-line bg-canvas px-5 py-4">
                  <div className="flex items-start justify-between gap-3">
                    <p lang={htmlLang} className="text-[15px] font-semibold text-ink-muted">
                      {t.question.yourAnswer}
                      <En size="sm" className="font-normal">{en.question.yourAnswer}</En>
                    </p>
                    <Button type="button" variant="ghost" size="sm" onClick={() => setDraft(null)}>
                      <Eraser className="h-4 w-4" aria-hidden="true" />
                      <span lang={htmlLang}>{t.question.clear}</span>
                    </Button>
                  </div>
                  <p lang={htmlLang} className="mt-1 text-[26px] leading-snug text-ink">{draft.text}</p>
                </div>
              )}
              <div className="flex flex-wrap items-center justify-between gap-3 border-t border-line pt-6">
                <p lang={htmlLang} className="text-[16px] font-semibold text-marigold-deep">
                  {ready && t.record.notSentYet}
                  {ready && <En className="font-normal">{en.record.notSentYet}</En>}
                </p>
                <Button
                  type="button"
                  variant="done"
                  size="xl"
                  disabled={!ready}
                  onClick={() => void send(chosen ? { code: chosen } : { text: draft?.text.trim() ?? "", source: draft?.source ?? "typed" })}
                >
                  <Check className="h-7 w-7 shrink-0" aria-hidden="true" />
                  <span className="flex flex-col items-start leading-tight">
                    <span lang={htmlLang}>{t.record.sendToDoctor}</span>
                    <En size="sm" onDark className="mt-0.5">{en.record.sendToDoctor}</En>
                  </span>
                </Button>
              </div>
            </div>
          )}
          {error && (
            <p className="mt-3 text-center text-[18px] font-semibold text-alert">
              {error}
              <En className="font-normal text-alert">{en.question.sendError}</En>
            </p>
          )}
        </div>
      </div>
    </section>
  );
}
