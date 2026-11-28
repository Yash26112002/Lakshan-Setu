import { useEffect, useRef, useState } from "react";
import { Keyboard, Mic, Send, Square } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useVoice } from "@/lib/voice/useVoice";
import { cn } from "@/lib/utils";

/** Answer by speaking (one sentence) or by typing. Calls onSubmit once per answer. */
export function VoiceAnswer({
  onSubmit,
  disabled,
  big = false,
  autoStart = false,
  label = "बोलकर जवाब दीजिए",
}: {
  onSubmit: (text: string, source: "browser" | "sarvam" | "typed") => void;
  disabled?: boolean;
  big?: boolean;
  autoStart?: boolean;
  label?: string;
}) {
  const [typed, setTyped] = useState("");
  const [showTyped, setShowTyped] = useState(false);
  const onSubmitRef = useRef(onSubmit);
  onSubmitRef.current = onSubmit;

  const { supported, listening, interimText, error, startListening, stopListening, toggleListening } = useVoice({
    onFinalTranscript: (text, source) => {
      stopListening();
      onSubmitRef.current(text, source);
    },
  });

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
          disabled={disabled || !supported}
          aria-label={listening ? "रुकें" : label}
          className={cn(
            "relative flex items-center justify-center rounded-full text-white transition-colors disabled:opacity-40",
            big ? "h-28 w-28" : "h-[72px] w-[72px]",
            listening ? "bg-alert" : "bg-stamp hover:bg-stamp-deep"
          )}
        >
          {listening && <span aria-hidden="true" className="absolute inset-0 rounded-full bg-alert/40 animate-ring-out" />}
          {listening ? <Square className={big ? "h-10 w-10" : "h-7 w-7"} /> : <Mic className={big ? "h-12 w-12" : "h-8 w-8"} />}
        </button>
        <div lang="hi" className="max-w-[22rem] text-[19px] text-ink-muted">
          {listening ? (interimText ? <span className="text-ink">{interimText}</span> : "सुन रहे हैं… बोलिए") : label}
        </div>
      </div>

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
            lang="hi"
            value={typed}
            onChange={(e) => setTyped(e.target.value)}
            placeholder="यहाँ लिखिए…"
            aria-label="लिखकर जवाब"
            className="field h-16 flex-1 text-[22px]"
            disabled={disabled}
          />
          <Button type="submit" size="lg" disabled={disabled || !typed.trim()} aria-label="भेजें">
            <Send className="h-5 w-5" />
          </Button>
        </form>
      ) : (
        <button
          type="button"
          onClick={() => setShowTyped(true)}
          className="inline-flex items-center gap-2 rounded-lg px-2 py-1 text-[16px] text-ink-muted hover:text-ink"
        >
          <Keyboard className="h-4 w-4" aria-hidden="true" /> लिखकर बताना है?
        </button>
      )}
    </div>
  );
}
