import { useCallback, useEffect, useRef, useState } from "react";
import { Check, Keyboard, Mic, Send, Square, Volume2 } from "lucide-react";
import { FollowUpCard } from "@/components/FollowUpCard";
import { LiveTranscript, type TranscriptLine } from "@/components/LiveTranscript";
import { MedicineNotice } from "@/components/MedicineNotice";
import { RedFlagBanner } from "@/components/RedFlagBanner";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import type { StoredVisit } from "@/lib/auth";
import type { FinishResponse, FollowUpQuestion, MatchResult, TurnResult } from "@/lib/types";
import { cn } from "@/lib/utils";
import { useVoice } from "@/lib/voice/useVoice";
import type { Speaker } from "./PatientApp";

type Source = "browser" | "sarvam" | "typed";

export function RecordStage({
  visit,
  speaker,
  onSubmitted,
}: {
  visit: StoredVisit;
  speaker: Speaker;
  onSubmitted: () => void;
}) {
  const [lines, setLines] = useState<TranscriptLine[]>([]);
  const [chips, setChips] = useState<MatchResult[]>([]);
  const [followUp, setFollowUp] = useState<FollowUpQuestion | null>(null);
  const [redAlertHi, setRedAlertHi] = useState<string | null>(null);
  const [medicineNotice, setMedicineNotice] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [sending, setSending] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);
  const [showTyped, setShowTyped] = useState(false);
  const [typed, setTyped] = useState("");

  const followUpRef = useRef<FollowUpQuestion | null>(null);
  followUpRef.current = followUp;
  const submittedRef = useRef(false);
  const handleFinalRef = useRef<(t: string, s: Source, gist?: string) => Promise<void>>(async () => {});

  const voice = useVoice({
    onFinalTranscript: (t, s, gist) => void handleFinalRef.current(t, s, gist),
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
      await speaker.say(`नमस्ते ${visit.name} जी। आपका नंबर ${visit.token_no} है। माइक दबाइए और अपनी तकलीफ़ बताइए।`);
      if (voice.supported && !submittedRef.current) void voice.startListening();
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!voice.supported || voice.error === "not-allowed" || voice.error === "service-not-allowed") setShowTyped(true);
  }, [voice.supported, voice.error]);

  const sendToDoctor = useCallback(
    async (alreadySubmitted = false) => {
      submittedRef.current = true;
      voice.stopListening();
      setSending(true);
      try {
        if (!alreadySubmitted) await api.post<FinishResponse>(`/sessions/${visit.id}/finish`);
        await speaker.say("आपकी बात डॉक्टर साहब तक पहुँच गई है। स्क्रीन के पास रहिए, डॉक्टर साहब कुछ पूछ सकते हैं।");
        onSubmitted();
      } catch {
        submittedRef.current = false;
        setServerError("भेज नहीं पाए। इंटरनेट देखकर फिर से दबाइए।");
      } finally {
        setSending(false);
      }
    },
    [onSubmitted, speaker, visit.id, voice]
  );

  const applyTurn = useCallback(
    async (res: TurnResult, spoken?: string, source: Source = "browser") => {
      if (spoken) setLines((prev) => [...prev, { text: spoken, matches: res.matches }]);
      if (res.matches.length) setChips((prev) => [...prev, ...res.matches]);
      setFollowUp(res.follow_up);
      if (res.alert) setRedAlertHi(res.alert.alert_hi);
      if (res.medicine_request) setMedicineNotice(true);
      // "बस" / "हो गया" by voice: the server already queued the visit.
      if (source !== "typed" && res.say_hi.includes("पहुँच गई")) {
        await sendToDoctor(true);
        return;
      }
      if (res.say_hi) await say(res.say_hi);
    },
    [say, sendToDoctor]
  );

  const handleText = useCallback(
    async (text: string, source: Source = "browser", englishGist?: string) => {
      const clean = text.trim();
      if (!clean || submittedRef.current) return;
      setProcessing(true);
      setServerError(null);
      try {
        const fu = followUpRef.current;
        const res = fu
          ? await api.post<TurnResult>(`/sessions/${visit.id}/follow-ups/${fu.id}`, { text: clean })
          : await api.post<TurnResult>(`/sessions/${visit.id}/utterances`, {
              text: clean,
              source,
              english_gist: englishGist,
            });
        await applyTurn(res, clean, source);
      } catch {
        setServerError("सर्वर से संपर्क नहीं हो पा रहा है। फिर से बोलिए।");
      } finally {
        setProcessing(false);
      }
    },
    [applyTurn, visit.id]
  );
  handleFinalRef.current = handleText;

  const pickOption = useCallback(
    async (code: string) => {
      const fu = followUpRef.current;
      if (!fu) return;
      setProcessing(true);
      try {
        const res = await api.post<TurnResult>(`/sessions/${visit.id}/follow-ups/${fu.id}`, { code });
        await applyTurn(res);
      } catch {
        setServerError("सर्वर से संपर्क नहीं हो पा रहा है।");
      } finally {
        setProcessing(false);
      }
    },
    [applyTurn, visit.id]
  );

  // Space toggles the mic (kiosk keyboard shortcut).
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.code !== "Space") return;
      const tag = (e.target as HTMLElement | null)?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "BUTTON") return;
      e.preventDefault();
      voice.toggleListening();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [voice]);

  const canSend = lines.length > 0 && !processing && !sending;

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 lang="hi" className="font-display text-[36px] leading-tight text-ink sm:text-[42px]">
          {visit.name} जी, अपनी तकलीफ़ बताइए
        </h1>
        <p lang="hi" className="mt-2 text-[20px] text-ink-muted">
          जैसे घर पर बोलते हैं, वैसे ही बोलिए। हरियाणवी भी चलेगी।
        </p>
      </div>

      {redAlertHi && <RedFlagBanner alertHi={redAlertHi} />}

      {serverError && (
        <p role="alert" lang="hi" className="rounded-2xl bg-alert-soft px-5 py-3 text-[19px] font-semibold text-alert">
          {serverError}
        </p>
      )}
      {voice.error && !["no-speech", "aborted"].includes(voice.error) && (
        <p lang="hi" className="rounded-2xl border border-marigold/50 bg-marigold-soft px-5 py-3 text-[18px] text-ink">
          माइक नहीं चल पाया ({voice.error})। नीचे लिखकर बताइए, या ब्राउज़र में माइक की अनुमति दीजिए।
        </p>
      )}

      <LiveTranscript lines={lines} interimText={voice.interimText} processing={processing} />

      {chips.length > 0 && (
        <div className="rounded-[22px] border border-line bg-paper px-6 py-5">
          <p lang="hi" className="text-[16px] font-semibold text-ink-muted">
            डॉक्टर के लिए लिखा गया
          </p>
          <ul className="mt-3 flex flex-wrap gap-2">
            {chips.map((m, i) => (
              <li
                key={`${m.phrase_id}-${i}`}
                className="inline-flex items-center gap-2 rounded-full border border-line bg-canvas px-3.5 py-1.5 text-[17px]"
              >
                <span lang="hi" className="hl">{m.patient_words}</span>
                <span className={cn("font-semibold", m.needs_follow_up ? "text-ink-muted" : "text-stamp")}>{m.label_en}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {medicineNotice && <MedicineNotice />}

      {followUp && <FollowUpCard followUp={followUp} disabled={processing} onSelect={(c) => void pickOption(c)} />}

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
            disabled={!voice.supported || sending}
            aria-label={voice.listening ? "माइक बंद करें" : "माइक चालू करें"}
            className={cn(
              "relative z-10 flex h-32 w-32 items-center justify-center rounded-full text-white shadow-lift transition-colors disabled:opacity-40",
              voice.listening ? "bg-alert" : "bg-stamp hover:bg-stamp-deep"
            )}
          >
            {voice.listening ? <Square className="h-11 w-11" /> : <Mic className="h-14 w-14" />}
          </button>
        </div>
        <p lang="hi" className="text-[19px] text-ink-muted">
          {voice.listening ? "सुन रहे हैं… बोलते रहिए" : "बोलने के लिए माइक दबाइए"}
        </p>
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
            lang="hi"
            value={typed}
            onChange={(e) => setTyped(e.target.value)}
            placeholder="अपनी तकलीफ़ यहाँ लिखिए…"
            aria-label="तकलीफ़ लिखिए"
            className="field h-16 flex-1 text-[22px]"
          />
          <Button type="submit" size="lg" disabled={processing || !typed.trim()} aria-label="भेजें">
            <Send className="h-5 w-5" />
          </Button>
        </form>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-line pt-6">
        <div className="flex gap-2">
          <Button type="button" variant="outline" size="lg" onClick={() => void speaker.replay()}>
            <Volume2 className="h-6 w-6" aria-hidden="true" />
            <span lang="hi">फिर से सुनें</span>
          </Button>
          <Button
            type="button"
            variant="outline"
            size="lg"
            aria-pressed={showTyped}
            aria-label="लिखकर बताएँ"
            onClick={() => setShowTyped((v) => !v)}
          >
            <Keyboard className="h-6 w-6" aria-hidden="true" />
          </Button>
        </div>
        <Button type="button" variant="done" size="xl" disabled={!canSend} onClick={() => void sendToDoctor()}>
          <Check className="h-7 w-7" aria-hidden="true" />
          <span lang="hi">डॉक्टर को भेजें</span>
        </Button>
      </div>
      {lines.length === 0 && (
        <p lang="hi" className="-mt-3 text-right text-[16px] text-ink-faint">
          कुछ बोलने के बाद यह बटन चालू होगा। बोलकर “बस” कहने से भी भेज दिया जाएगा।
        </p>
      )}
    </div>
  );
}
