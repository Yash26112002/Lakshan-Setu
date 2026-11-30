import { useCallback, useEffect, useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2, RotateCcw, Volume2 } from "lucide-react";
import { Logo } from "@/components/brand/Logo";
import { EnglishToggle } from "@/components/patient/EnglishToggle";
import { StepRail } from "@/components/patient/StepRail";
import { ApiError, api } from "@/lib/api";
import { getStoredVisit, setStoredVisit, type StoredVisit } from "@/lib/auth";
import type { PatientLang, PatientState } from "@/lib/types";
import { cn } from "@/lib/utils";
import { useSpeaker } from "@/lib/voice/useSpeaker";
import { EnglishHelpProvider, LanguageProvider, useEnglishHelp, useLanguage, useT } from "@/i18n";
import { ClosedStage, DoneStage } from "./DoneStage";
import { QuestionStage } from "./QuestionStage";
import { RecordStage } from "./RecordStage";
import { SignupStage } from "./SignupStage";
import { WaitingStage } from "./WaitingStage";

type Stage = "signup" | "loading" | "record" | "waiting" | "question" | "done" | "closed";

function stageOf(state: PatientState): Stage {
  switch (state.status) {
    case "intake":
      return "record";
    case "waiting":
    case "in_consult":
      return state.question ? "question" : "waiting";
    case "done":
      return "done";
    default:
      return "closed";
  }
}

const STEP_INDEX: Record<Stage, number> = {
  signup: 0,
  loading: 1,
  record: 1,
  waiting: 2,
  question: 2,
  done: 3,
  closed: 3,
};

export type Speaker = ReturnType<typeof useSpeaker>;

export default function PatientApp() {
  const [visit, setVisit] = useState<StoredVisit | null>(() => getStoredVisit());
  // The language chosen on the signup screen, before the visit exists.
  const [draftLang, setDraftLang] = useState<PatientLang>("hi");
  const lang = visit?.language ?? draftLang;

  return (
    <EnglishHelpProvider>
      <LanguageProvider lang={lang} setLang={setDraftLang}>
        <PatientScreens visit={visit} setVisit={setVisit} />
      </LanguageProvider>
    </EnglishHelpProvider>
  );
}

function PatientScreens({
  visit,
  setVisit,
}: {
  visit: StoredVisit | null;
  setVisit: (v: StoredVisit | null) => void;
}) {
  const { lang, htmlLang } = useLanguage();
  const { on: helpOn } = useEnglishHelp();
  const t = useT();
  const speaker = useSpeaker(lang);
  const queryClient = useQueryClient();

  const { data: state, error } = useQuery<PatientState>({
    queryKey: ["patient-state", visit?.id],
    queryFn: () => api.get<PatientState>(`/sessions/${visit!.id}/state`),
    enabled: visit !== null,
    refetchInterval: 2000,
    retry: (count, err) => !(err instanceof ApiError && err.status === 404) && count < 3,
  });

  const reset = useCallback(() => {
    speaker.stop();
    setStoredVisit(null);
    setVisit(null);
    queryClient.removeQueries({ queryKey: ["patient-state"] });
  }, [queryClient, setVisit, speaker]);

  // The visit no longer exists on the server (database reset): start fresh.
  useEffect(() => {
    if (error instanceof ApiError && error.status === 404) reset();
  }, [error, reset]);

  const stage: Stage = !visit ? "signup" : !state ? "loading" : stageOf(state);

  // Tell the patient when the doctor starts reading (once per visit).
  const announcedConsult = useRef<number | null>(null);
  useEffect(() => {
    if (state?.status === "in_consult" && !state.question && announcedConsult.current !== state.id) {
      announcedConsult.current = state.id;
      void speaker.say(t.app.doctorReading);
    }
  }, [state, speaker, t]);

  const refresh = useCallback(
    () => queryClient.invalidateQueries({ queryKey: ["patient-state", visit?.id] }),
    [queryClient, visit?.id]
  );

  return (
    <div lang={htmlLang} className="min-h-screen bg-canvas">
      <header className="sticky top-0 z-30 border-b border-line bg-paper/95 backdrop-blur">
        <div className="mx-auto flex h-[72px] max-w-[1100px] items-center justify-between gap-2 px-3 sm:gap-4 sm:px-5">
          <div className="shrink-0">
            <Logo to="/" compact />
          </div>
          <StepRail current={STEP_INDEX[stage]} />
          <div className="flex items-center gap-2 sm:gap-3">
            <EnglishToggle />
            {visit && (
              <span className="hidden rounded-xl bg-canvas px-3 py-1 text-center leading-tight lg:block">
                <span lang={htmlLang} className="block text-[12px] text-ink-muted">{t.app.number}</span>
                <span className="tabular text-[20px] font-bold text-ink">#{visit.token_no}</span>
              </span>
            )}
            {visit && <NewPatientButton onConfirm={reset} confirmFirst={stage !== "done" && stage !== "closed"} />}
          </div>
        </div>
      </header>

      {speaker.blocked && (
        <div className="sticky top-[72px] z-20 flex justify-center px-4 pt-3">
          <button
            type="button"
            onClick={() => void speaker.replay()}
            className="inline-flex items-center gap-3 rounded-full bg-ink px-6 py-3 text-[19px] font-semibold text-white shadow-lift"
          >
            <Volume2 className="h-6 w-6" aria-hidden="true" />
            <span lang={htmlLang}>{t.app.tapToHear}</span>
          </button>
        </div>
      )}

      <main className={cn("mx-auto w-full max-w-[860px] px-5 pb-16", helpOn ? "pt-6" : "pt-8 sm:pt-10")}>
        {stage === "signup" && (
          <SignupStage
            speaker={speaker}
            onCreated={(v) => {
              setStoredVisit(v);
              setVisit(v);
            }}
          />
        )}
        {stage === "loading" && (
          <div className="flex justify-center py-24 text-ink-muted">
            <Loader2 className="h-8 w-8 animate-spin" aria-label="Loading" />
          </div>
        )}
        {stage === "record" && visit && state && (
          <RecordStage visit={visit} speaker={speaker} onSubmitted={refresh} />
        )}
        {stage === "waiting" && state && <WaitingStage state={state} onRefresh={refresh} />}
        {stage === "question" && state?.question && (
          // Keyed by question: each new question starts with an empty answer.
          <QuestionStage key={state.question.id} state={state} question={state.question} speaker={speaker} onAnswered={refresh} />
        )}
        {stage === "done" && state?.prescription && (
          <DoneStage state={state} prescription={state.prescription} speaker={speaker} onNewPatient={reset} />
        )}
        {stage === "closed" && state && <ClosedStage state={state} speaker={speaker} onNewPatient={reset} />}
      </main>
    </div>
  );
}

function NewPatientButton({ onConfirm, confirmFirst }: { onConfirm: () => void; confirmFirst: boolean }) {
  const t = useT();
  const { htmlLang } = useLanguage();
  const [armed, setArmed] = useState(false);
  useEffect(() => {
    if (!armed) return;
    const t = window.setTimeout(() => setArmed(false), 4000);
    return () => window.clearTimeout(t);
  }, [armed]);

  return (
    <button
      type="button"
      lang={htmlLang}
      aria-label={armed ? t.app.newPatientConfirm : t.app.newPatient}
      onClick={() => (confirmFirst && !armed ? setArmed(true) : onConfirm())}
      className={`inline-flex h-11 shrink-0 items-center gap-2 whitespace-nowrap rounded-xl px-3 text-[16px] font-semibold transition-colors ${
        armed ? "bg-alert text-white" : "text-ink-muted hover:bg-canvas hover:text-ink"
      }`}
    >
      <RotateCcw className="h-4 w-4 shrink-0" aria-hidden="true" />
      {/* Icon only on small screens, unless it is asking "are you sure?". */}
      <span className={armed ? undefined : "hidden lg:inline"}>{armed ? t.app.newPatientConfirm : t.app.newPatient}</span>
    </button>
  );
}
