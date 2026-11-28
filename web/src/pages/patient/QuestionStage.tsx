import { useCallback, useEffect, useRef, useState } from "react";
import { Loader2, Volume2 } from "lucide-react";
import { Avatar } from "@/components/Avatar";
import { VoiceAnswer } from "@/components/patient/VoiceAnswer";
import { Button } from "@/components/ui/button";
import { useLanguage, useT } from "@/i18n";
import { api } from "@/lib/api";
import type { ConsultQuestion, PatientLang, PatientState } from "@/lib/types";
import type { Speaker } from "./PatientApp";

/** The doctor's question in the patient's language. Punjabi patients get the Punjabi text when
 *  the server has one; otherwise they get the Hindi text, read with the Hindi voice. */
function questionText(question: ConsultQuestion, lang: PatientLang): { text: string; spokenLang: PatientLang } {
  if (lang === "pa" && question.text_pa) return { text: question.text_pa, spokenLang: "pa" };
  return { text: question.text_hi, spokenLang: lang === "pa" ? "hi" : lang };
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

  const send = useCallback(
    async (body: { text: string; source: string }) => {
      setBusy(true);
      setError(null);
      try {
        await api.post(`/sessions/${state.id}/questions/${question.id}/answer`, body);
        void speaker.say(t.question.sentThanks);
        onAnswered();
      } catch {
        setError(t.question.sendError);
      } finally {
        setBusy(false);
      }
    },
    [onAnswered, question.id, speaker, state.id, t]
  );

  const doctorName = state.doctor?.name ?? t.question.defaultDoctor;

  return (
    <section className="overflow-hidden rounded-[28px] border-2 border-marigold bg-paper shadow-lift" aria-live="assertive">
      <div className="flex items-center justify-between gap-4 bg-marigold-soft px-7 py-4">
        <p className="inline-flex items-center gap-3 text-[18px] font-semibold text-ink">
          <Avatar name={doctorName} className="h-10 w-10 text-[14px]" />
          <span lang={htmlLang}>{t.question.header(doctorName)}</span>
        </p>
        <Button variant="outline" onClick={() => void speaker.say(text, spokenLang)}>
          <Volume2 className="h-5 w-5" aria-hidden="true" />
          <span lang={htmlLang}>{t.question.hearAgain}</span>
        </Button>
      </div>

      <div className="flex flex-col gap-8 px-7 pb-9 pt-7">
        <h1 lang={spokenLang === "pa" ? "pa" : "hi"} className="font-display text-[36px] leading-snug text-ink sm:text-[44px]">
          {text}
        </h1>

        <div>
          {busy ? (
            <p className="flex items-center justify-center gap-3 text-[20px] text-ink-muted">
              <Loader2 className="h-6 w-6 animate-spin" aria-hidden="true" />
              <span lang={htmlLang}>{t.question.sending}</span>
            </p>
          ) : (
            <VoiceAnswer
              key={`${question.id}-${readyToListen}`}
              big
              autoStart={readyToListen}
              label={t.question.answerLabel}
              onSubmit={(answer, source) => void send({ text: answer, source })}
            />
          )}
          {error && <p className="mt-3 text-center text-[18px] font-semibold text-alert">{error}</p>}
        </div>
      </div>
    </section>
  );
}
