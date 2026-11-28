import { useCallback, useEffect, useRef, useState } from "react";
import { Check, Keyboard, Mic, Send, Square, Volume2 } from "lucide-react";
import { LiveTranscript, type TranscriptLine } from "@/components/LiveTranscript";
import { MedicineNotice } from "@/components/MedicineNotice";
import { VoiceOffNote } from "@/components/VoiceOffNote";
import { Button } from "@/components/ui/button";
import { useLanguage, useT } from "@/i18n";
import { api } from "@/lib/api";
import type { StoredVisit } from "@/lib/auth";
import type { FinishResponse, MatchResult, TurnResult } from "@/lib/types";
import { cn } from "@/lib/utils";
import { useVoice } from "@/lib/voice/useVoice";
import type { Speaker } from "./PatientApp";

type Source = "sarvam" | "typed";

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
  const { lang, htmlLang } = useLanguage();
  const [lines, setLines] = useState<TranscriptLine[]>([]);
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

  const sendToDoctor = useCallback(
    async (alreadySubmitted = false) => {
      submittedRef.current = true;
      voice.stopListening();
      setSending(true);
      try {
        if (!alreadySubmitted) await api.post<FinishResponse>(`/sessions/${visit.id}/finish`);
        await speaker.say(t.record.sent);
        onSubmitted();
      } catch {
        submittedRef.current = false;
        setServerError(t.record.sendError);
      } finally {
        setSending(false);
      }
    },
    [onSubmitted, speaker, t, visit.id, voice]
  );

  const handleText = useCallback(
    async (text: string, source: Source = "sarvam", englishGist?: string) => {
      const clean = text.trim();
      if (!clean || submittedRef.current) return;
      setProcessing(true);
      setServerError(null);
      try {
        const res = await api.post<TurnResult>(`/sessions/${visit.id}/utterances`, {
          text: clean,
          source,
          english_gist: englishGist,
        });
        setLines((prev) => [...prev, { text: clean, matches: res.matches }]);
        const spoken = res.matches.filter((m) => !m.negated);
        if (spoken.length) setChips((prev) => [...prev, ...spoken]);
        if (res.medicine_request) setMedicineNotice(true);
        // "बस" / "ਬੱਸ": the server already queued the visit.
        if (res.finished) {
          await sendToDoctor(true);
          return;
        }
        if (res.say) await say(res.say);
      } catch {
        setServerError(t.record.serverError);
      } finally {
        setProcessing(false);
      }
    },
    [say, sendToDoctor, t, visit.id]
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
    <div className="flex flex-col gap-6">
      <div>
        <h1 lang={htmlLang} className="font-display text-[36px] leading-tight text-ink sm:text-[42px]">
          {t.record.title(visit.name)}
        </h1>
        <p lang={htmlLang} className="mt-2 text-[20px] text-ink-muted">
          {t.record.subtitle}
        </p>
      </div>

      {serverError && (
        <p role="alert" lang={htmlLang} className="rounded-2xl bg-alert-soft px-5 py-3 text-[19px] font-semibold text-alert">
          {serverError}
        </p>
      )}
      {voice.error && !["unsupported"].includes(voice.error) && (
        <p lang={htmlLang} className="rounded-2xl border border-marigold/50 bg-marigold-soft px-5 py-3 text-[18px] text-ink">
          {t.record.micError(voice.error)}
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
          </p>
          <ul className="mt-3 flex flex-wrap gap-2">
            {chips.map((m, i) => (
              <li
                key={`${m.phrase_id}-${i}`}
                className="inline-flex items-center gap-2 rounded-full border border-line bg-canvas px-3.5 py-1.5 text-[17px]"
              >
                <span className="hl">{m.patient_words}</span>
                <span className={cn("font-semibold", m.ambiguous ? "text-ink-muted" : "text-stamp")}>{m.label_en}</span>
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

      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-line pt-6">
        <div className="flex gap-2">
          <Button type="button" variant="outline" size="lg" onClick={() => void speaker.replay()}>
            <Volume2 className="h-6 w-6" aria-hidden="true" />
            <span lang={htmlLang}>{t.record.replay}</span>
          </Button>
          <Button
            type="button"
            variant="outline"
            size="lg"
            aria-pressed={showTyped}
            aria-label={t.record.typeToggleAria}
            onClick={() => setShowTyped((v) => !v)}
          >
            <Keyboard className="h-6 w-6" aria-hidden="true" />
          </Button>
        </div>
        <Button type="button" variant="done" size="xl" disabled={!canSend} onClick={() => void sendToDoctor()}>
          <Check className="h-7 w-7" aria-hidden="true" />
          <span lang={htmlLang}>{t.record.sendToDoctor}</span>
        </Button>
      </div>
      {lines.length === 0 && (
        <p lang={htmlLang} className="-mt-3 text-right text-[16px] text-ink-faint">
          {t.record.sendHint}
        </p>
      )}
    </div>
  );
}
