import { useCallback, useEffect, useRef, useState } from "react";
import { Check, Keyboard, Mic, Send, Square, Volume2 } from "lucide-react";
import { LiveTranscript, type TranscriptLine } from "@/components/LiveTranscript";
import { MedicineNotice } from "@/components/MedicineNotice";
import { VoiceOffNote } from "@/components/VoiceOffNote";
import { Button } from "@/components/ui/button";
import { En, useEn, useEnglishHelp, useLanguage, useT } from "@/i18n";
import { api } from "@/lib/api";
import type { StoredVisit } from "@/lib/auth";
import type { FinishResponse, MatchResult, TurnResult } from "@/lib/types";
import { cn } from "@/lib/utils";
import { useVoice } from "@/lib/voice/useVoice";
import type { Speaker } from "./PatientApp";

type Source = "sarvam" | "typed";
/** A line the patient said. It stays on the kiosk until "send to doctor": the doctor sees nothing before that. */
type KeptLine = TranscriptLine & { source: Source; english_gist?: string };

export function RecordStage({
  visit,
  speaker,
  onSubmitted,
}: {
  visit: StoredVisit;
  speaker: Speaker;
  onSubmitted: () => void;
}) {
  const t = useT();
  const en = useEn();
  const { on: helpOn } = useEnglishHelp();
  const { lang, htmlLang } = useLanguage();
  const [lines, setLines] = useState<KeptLine[]>([]);
  const [chips, setChips] = useState<MatchResult[]>([]);
  const [medicineNotice, setMedicineNotice] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [sending, setSending] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);
  const [showTyped, setShowTyped] = useState(false);
  const [typed, setTyped] = useState("");

  const submittedRef = useRef(false);
  const handleFinalRef = useRef<(t: string, s: Source, gist?: string) => Promise<void>>(async () => {});

  const voice = useVoice({
    language: lang,
    onFinalTranscript: (text, source, gist) => void handleFinalRef.current(text, source, gist),
  });
  const listeningRef = useRef(false);
  listeningRef.current = voice.listening;

  /** Speak without the microphone hearing the app's own voice, then resume. */
  const say = useCallback(
    async (text: string, resume = true) => {
      const wasListening = listeningRef.current;
      if (wasListening) voice.stopListening();
      await speaker.say(text);
      if (resume && wasListening && !submittedRef.current) void voice.startListening();
    },
    [speaker, voice]
  );

  // Greet by name once, then open the microphone.
  const greeted = useRef(false);
  useEffect(() => {
    if (greeted.current) return;
    greeted.current = true;
    void (async () => {
      await speaker.say(t.record.greeting(visit.name, visit.token_no));
      if (voice.supported && !submittedRef.current) void voice.startListening();
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Without voice, or when the microphone is refused, typing is the way in.
  useEffect(() => {
    if (!voice.supported || voice.error === "not-allowed") setShowTyped(true);
  }, [voice.supported, voice.error]);

  // Everything the patient said reaches the doctor here, all together, and only when they press the button.
  const sendToDoctor = useCallback(async () => {
    submittedRef.current = true;
    voice.stopListening();
    setSending(true);
    setServerError(null);
    try {
      await api.post<FinishResponse>(`/sessions/${visit.id}/finish`, {
        lines: lines.map(({ text, source, english_gist }) => ({ text, source, english_gist })),
      });
      await speaker.say(t.record.sent);
      onSubmitted();
    } catch {
      submittedRef.current = false; // the lines are still here: pressing the button again sends them
      setServerError(t.record.sendError);
    } finally {
      setSending(false);
    }
  }, [lines, onSubmitted, speaker, t, visit.id, voice]);

  const handleText = useCallback(
    async (text: string, source: Source = "sarvam", englishGist?: string) => {
      const clean = text.trim();
      if (!clean || submittedRef.current) return;
      setProcessing(true);
      setServerError(null);
      try {
        // Only a preview (highlights and a short reply): nothing is saved until "send to doctor".
        const res = await api.post<TurnResult>(`/sessions/${visit.id}/utterances/preview`, { text: clean, source });
        setLines((prev) => [...prev, { text: clean, matches: res.matches, source, english_gist: englishGist }]);
        const spoken = res.matches.filter((m) => !m.negated);
        if (spoken.length) setChips((prev) => [...prev, ...spoken]);
        if (res.medicine_request) setMedicineNotice(true);
        if (res.say) await say(res.say);
      } catch {
        setServerError(t.record.serverError);
      } finally {
        setProcessing(false);
      }
    },
    [say, t, visit.id]
  );
  handleFinalRef.current = handleText;

  // Space toggles the mic (kiosk keyboard shortcut).
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.code !== "Space") return;
      const tag = (e.target as HTMLElement | null)?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "BUTTON") return;
      e.preventDefault();
      if (voice.supported) voice.toggleListening();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [voice]);

  const canSend = lines.length > 0 && !processing && !sending;

  return (
    <div className={cn("flex flex-col", helpOn ? "gap-5" : "gap-6")}>
      <div>
        <h1
          lang={htmlLang}
          className={cn("font-display text-[36px] leading-tight text-ink", helpOn ? "sm:text-[40px]" : "sm:text-[42px]")}
        >
          {t.record.title(visit.name)}
        </h1>
        <En>{en.record.title(visit.name)}</En>
        <p lang={htmlLang} className="mt-2 text-[20px] text-ink-muted">
          {t.record.subtitle}
        </p>
      </div>

      {serverError && (
        <p role="alert" lang={htmlLang} className="rounded-2xl bg-alert-soft px-5 py-3 text-[19px] font-semibold text-alert">
          {serverError}
          <En className="font-normal text-alert">{serverError === t.record.sendError ? en.record.sendError : en.record.serverError}</En>
        </p>
      )}
      {voice.error && !["unsupported"].includes(voice.error) && (
        <p lang={htmlLang} className="rounded-2xl border border-marigold/50 bg-marigold-soft px-5 py-3 text-[18px] text-ink">
          {t.record.micError(voice.error)}
          <En className="text-ink-muted">{en.record.micError(voice.error)}</En>
        </p>
      )}

      <LiveTranscript
        lines={lines}
        interimText={voice.transcribing ? t.record.understanding : ""}
        processing={processing}
      />

      {chips.length > 0 && (
        <div className="rounded-[22px] border border-line bg-paper px-6 py-5">
          <p lang={htmlLang} className="text-[16px] font-semibold text-ink-muted">
            {t.record.chipsHeading}
            <En size="sm" className="font-normal">{en.record.chipsHeading}</En>
          </p>
          <ul className="mt-3 flex flex-wrap gap-2">
            {chips.map((m, i) => (
              <li
                key={`${m.phrase_id}-${i}`}
                className="rounded-[18px] border border-line bg-canvas px-3.5 py-1.5 text-[17px]"
              >
                <span className="hl">{m.patient_words}</span>
                <En size="sm" className={cn("mt-0 font-semibold", m.ambiguous ? "text-ink-muted" : "text-stamp")}>
                  {m.label_en}
                </En>
              </li>
            ))}
          </ul>
        </div>
      )}

      {medicineNotice && <MedicineNotice />}

      {/* Microphone */}
      <div className="flex flex-col items-center gap-3 py-2">
        <div className="relative flex items-center justify-center">
          {voice.listening && (
            <>
              <span aria-hidden="true" className="absolute h-32 w-32 rounded-full bg-alert/30 animate-ring-out" />
              <span
                aria-hidden="true"
                className="absolute h-32 w-32 rounded-full bg-alert/20 animate-ring-out [animation-delay:1.3s]"
              />
            </>
          )}
          <button
            type="button"
            onClick={voice.toggleListening}
            disabled={!voice.supported || sending || voice.transcribing}
            aria-label={voice.listening ? t.record.micStopAria : t.record.micStartAria}
            className={cn(
              "relative z-10 flex h-32 w-32 items-center justify-center rounded-full text-white shadow-lift transition-colors disabled:opacity-40",
              voice.listening ? "bg-alert" : "bg-stamp hover:bg-stamp-deep"
            )}
          >
            {voice.listening ? <Square className="h-11 w-11" /> : <Mic className="h-14 w-14" />}
          </button>
        </div>
        {voice.voiceOn ? (
          <p lang={htmlLang} className="text-[19px] text-ink-muted">
            {voice.listening ? t.record.listeningLine : t.record.tapToSpeak}
          </p>
        ) : (
          <VoiceOffNote />
        )}
        {/* One English line for the mic: the tap/listening hint and the subtitle together. */}
        <En className="mt-0 text-center">
          {voice.voiceOn
            ? `${voice.listening ? en.record.listeningLine : en.record.tapToSpeak}. ${en.record.subtitle}`
            : en.record.subtitle}
        </En>
      </div>

      {showTyped && (
        <form
          className="flex gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            const v = typed;
            setTyped("");
            void handleText(v, "typed");
          }}
        >
          <input
            lang={htmlLang}
            value={typed}
            onChange={(e) => setTyped(e.target.value)}
            placeholder={t.record.typedPlaceholder}
            aria-label={t.record.typedAria}
            className="field h-16 flex-1 text-[22px]"
          />
          <Button type="submit" size="lg" disabled={processing || !typed.trim()} aria-label={t.record.sendAria}>
            <Send className="h-5 w-5" />
          </Button>
        </form>
      )}

      <div className={cn("flex flex-wrap items-center justify-between gap-3 border-t border-line", helpOn ? "pt-4" : "pt-6")}>
        <div className="flex gap-2">
          <Button type="button" variant="outline" size="lg" onClick={() => void speaker.replay()}>
            <Volume2 className="h-6 w-6 shrink-0" aria-hidden="true" />
            <span className="flex flex-col items-start leading-tight">
              <span lang={htmlLang}>{t.record.replay}</span>
              <En size="sm" className="mt-0">{en.record.replay}</En>
            </span>
          </Button>
          <Button
            type="button"
            variant="outline"
            size="lg"
            aria-pressed={showTyped}
            aria-label={t.record.typeToggleAria}
            onClick={() => setShowTyped((v) => !v)}
          >
            <span className="flex flex-col items-center leading-tight">
              <Keyboard className="h-6 w-6" aria-hidden="true" />
              <En size="sm" className="mt-0">{en.record.typeToggleAria}</En>
            </span>
          </Button>
        </div>
        <Button type="button" variant="done" size="xl" disabled={!canSend} onClick={() => void sendToDoctor()}>
          <Check className="h-7 w-7 shrink-0" aria-hidden="true" />
          <span className="flex flex-col items-start leading-tight">
            <span lang={htmlLang}>{t.record.sendToDoctor}</span>
            <En size="sm" onDark className="mt-0.5">{en.record.sendToDoctor}</En>
          </span>
        </Button>
      </div>
      <p lang={htmlLang} className={cn("-mt-3 text-right text-[16px]", lines.length ? "font-semibold text-marigold-deep" : "text-ink-faint")}>
        {lines.length ? t.record.notSentYet : t.record.sendHint}
        <En className="font-normal">{lines.length ? en.record.notSentYet : en.record.sendHint}</En>
      </p>
    </div>
  );
}
