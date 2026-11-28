import { useCallback, useEffect, useRef, useState } from "react";
import { Loader2, Volume2 } from "lucide-react";
import { Avatar } from "@/components/Avatar";
import { VoiceAnswer } from "@/components/patient/VoiceAnswer";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import type { ConsultQuestion, PatientState } from "@/lib/types";
import type { Speaker } from "./PatientApp";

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
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [readyToListen, setReadyToListen] = useState(false);

  // Read each new question aloud once, then open the mic for free answers.
  const spokenFor = useRef<number | null>(null);
  useEffect(() => {
    if (spokenFor.current === question.id) return;
    spokenFor.current = question.id;
    setReadyToListen(false);
    void (async () => {
      await speaker.say(`डॉक्टर साहब पूछ रहे हैं। ${question.text_hi}`);
      setReadyToListen(true);
    })();
  }, [question.id, question.text_hi, speaker]);

  const send = useCallback(
    async (body: { text?: string; code?: string; source?: string }) => {
      setBusy(true);
      setError(null);
      try {
        await api.post(`/sessions/${state.id}/questions/${question.id}/answer`, body);
        void speaker.say("धन्यवाद। आपका जवाब डॉक्टर साहब को भेज दिया।");
        onAnswered();
      } catch {
        setError("जवाब नहीं भेज पाए। फिर से कोशिश कीजिए।");
      } finally {
        setBusy(false);
      }
    },
    [onAnswered, question.id, speaker, state.id]
  );

  const doctorName = state.doctor?.name ?? "डॉक्टर साहब";

  return (
    <section className="overflow-hidden rounded-[28px] border-2 border-marigold bg-paper shadow-lift" aria-live="assertive">
      <div className="flex items-center justify-between gap-4 bg-marigold-soft px-7 py-4">
        <p className="inline-flex items-center gap-3 text-[18px] font-semibold text-ink">
          <Avatar name={doctorName} className="h-10 w-10 text-[14px]" />
          <span lang="hi">{doctorName} पूछ रहे हैं</span>
        </p>
        <Button variant="outline" onClick={() => void speaker.say(question.text_hi)}>
          <Volume2 className="h-5 w-5" aria-hidden="true" />
          <span lang="hi">फिर से सुनें</span>
        </Button>
      </div>

      <div className="flex flex-col gap-8 px-7 pb-9 pt-7">
        <h1 lang="hi" className="font-display text-[36px] leading-snug text-ink sm:text-[44px]">
          {question.text_hi}
        </h1>

        <div>
          {busy ? (
            <p className="flex items-center justify-center gap-3 text-[20px] text-ink-muted">
              <Loader2 className="h-6 w-6 animate-spin" aria-hidden="true" />
              <span lang="hi">भेज रहे हैं…</span>
            </p>
          ) : (
            <VoiceAnswer
              key={`${question.id}-${readyToListen}`}
              big
              autoStart={readyToListen}
              label="माइक दबाकर जवाब बोलिए"
              onSubmit={(text, source) => void send({ text, source })}
            />
          )}
          {error && <p className="mt-3 text-center text-[18px] font-semibold text-alert">{error}</p>}
        </div>
      </div>
    </section>
  );
}
