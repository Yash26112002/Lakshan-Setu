import { useEffect, useRef, useState } from "react";
import { Keyboard, Loader2, Mic, Send, Square } from "lucide-react";
import { VoiceOffNote } from "@/components/VoiceOffNote";
import { Button } from "@/components/ui/button";
import { En, useEn, useLanguage, useT } from "@/i18n";
import { useVoice } from "@/lib/voice/useVoice";
import { cn } from "@/lib/utils";

/** Answer by speaking (one sentence) or by typing. Calls onSubmit once per answer, with the English gist
 *  speech-to-text made for a spoken one. */
export function VoiceAnswer({
  onSubmit,
  disabled,
  big = false,
  autoStart = false,
  label,
  labelEn,
}: {
  onSubmit: (text: string, source: "sarvam" | "typed", englishGist?: string) => void;
  disabled?: boolean;
  big?: boolean;
  autoStart?: boolean;
  label?: string;
  /** English help line for `label`. */
  labelEn?: string;
}) {
  const t = useT();
  const en = useEn();
  const { lang, htmlLang } = useLanguage();
  const shownLabel = label ?? t.voiceAnswer.defaultLabel;
  const [typed, setTyped] = useState("");
  const [showTyped, setShowTyped] = useState(false);
  const onSubmitRef = useRef(onSubmit);
  onSubmitRef.current = onSubmit;

  const { supported, listening, transcribing, error, startListening, stopListening, toggleListening } = useVoice({
    language: lang,
    onFinalTranscript: (text, source, englishGist) => {
      stopListening();
      onSubmitRef.current(text, source, englishGist);
    },
  });

  // No voice, or a refused microphone: typing is the way in.
  useEffect(() => {
    if (!supported || error) setShowTyped(true);
  }, [supported, error]);

  const started = useRef(false);
  useEffect(() => {
    if (autoStart && supported && !started.current && !disabled) {
      started.current = true;
      void startListening();
    }
  }, [autoStart, supported, disabled, startListening]);

  return (
    <div className="flex w-full flex-col items-center gap-4">
      <div className="flex items-center gap-4">
        <button
          type="button"
          onClick={toggleListening}
          disabled={disabled || !supported || transcribing}
          aria-label={listening ? t.voiceAnswer.stop : shownLabel}
          className={cn(
            "relative flex items-center justify-center rounded-full text-white transition-colors disabled:opacity-40",
            big ? "h-28 w-28" : "h-[72px] w-[72px]",
            listening ? "bg-alert" : "bg-stamp hover:bg-stamp-deep"
          )}
        >
          {listening && <span aria-hidden="true" className="absolute inset-0 rounded-full bg-alert/40 animate-ring-out" />}
          {transcribing ? (
            <Loader2 className={cn("animate-spin", big ? "h-10 w-10" : "h-7 w-7")} />
          ) : listening ? (
            <Square className={big ? "h-10 w-10" : "h-7 w-7"} />
          ) : (
            <Mic className={big ? "h-12 w-12" : "h-8 w-8"} />
          )}
        </button>
        <div lang={htmlLang} className="max-w-[22rem] text-[19px] text-ink-muted">
          {transcribing ? t.record.understanding : listening ? t.voiceAnswer.listening : shownLabel}
          <En>
            {transcribing
              ? en.record.understanding
              : listening
                ? en.voiceAnswer.listening
                : (labelEn ?? en.voiceAnswer.defaultLabel)}
          </En>
        </div>
      </div>
      <VoiceOffNote />

      {showTyped ? (
        <form
          className="flex w-full gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            const v = typed.trim();
            if (!v) return;
            setTyped("");
            onSubmit(v, "typed");
          }}
        >
          <input
            lang={htmlLang}
            value={typed}
            onChange={(e) => setTyped(e.target.value)}
            placeholder={t.voiceAnswer.typedPlaceholder}
            aria-label={t.voiceAnswer.typedAria}
            className="field h-16 flex-1 text-[22px]"
            disabled={disabled}
          />
          <Button type="submit" size="lg" disabled={disabled || !typed.trim()} aria-label={t.voiceAnswer.send}>
            <Send className="h-5 w-5" />
          </Button>
        </form>
      ) : (
        <button
          type="button"
          onClick={() => setShowTyped(true)}
          className="inline-flex items-center gap-2 rounded-lg px-2 py-1 text-[16px] text-ink-muted hover:text-ink"
        >
          <Keyboard className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span className="text-left">
            {t.voiceAnswer.typeInstead}
            <En size="sm" className="mt-0">{en.voiceAnswer.typeInstead}</En>
          </span>
        </button>
      )}
    </div>
  );
}
