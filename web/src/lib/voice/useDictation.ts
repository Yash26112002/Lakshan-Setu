import { useCallback, useEffect, useRef, useState } from "react";
import { useConfig } from "@/lib/useConfig";
import { micAvailable, transcribe, type SttLanguage } from "./stt";
import { startWavRecorder, type WavRecorderHandle } from "./wavRecorder";

/** Short dictation into a text field: record, send to /api/stt, hand the text to `onText`. */
export function useDictation(language: SttLanguage, onText: (text: string) => void) {
  const { data: config } = useConfig();
  const voiceOn = config?.voice === true;
  const supported = voiceOn && micAvailable();

  const [listening, setListening] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const handleRef = useRef<WavRecorderHandle | null>(null);
  const onTextRef = useRef(onText);
  onTextRef.current = onText;
  const languageRef = useRef(language);
  languageRef.current = language;

  const stop = useCallback(() => {
    const handle = handleRef.current;
    handleRef.current = null;
    setListening(false);
    if (!handle) return;
    setTranscribing(true);
    void (async () => {
      try {
        const { text } = await transcribe(await handle.stop(), languageRef.current);
        if (text.trim()) onTextRef.current(text.trim());
      } catch (err) {
        setError(err instanceof Error ? err.message : "stt-failed");
      } finally {
        setTranscribing(false);
      }
    })();
  }, []);

  const start = useCallback(async () => {
    setError(null);
    if (!supported) return;
    handleRef.current?.cancel();
    try {
      handleRef.current = await startWavRecorder();
      setListening(true);
    } catch (err) {
      setError(err instanceof Error && err.name === "NotAllowedError" ? "not-allowed" : "start-failed");
    }
  }, [supported]);

  const toggle = useCallback(() => (listening ? stop() : void start()), [listening, start, stop]);

  useEffect(() => () => handleRef.current?.cancel(), []);

  return { voiceOn, supported, listening, transcribing, error, start, stop, toggle };
}
