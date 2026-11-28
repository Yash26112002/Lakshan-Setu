import { useCallback, useEffect, useRef, useState } from "react";
import { useConfig } from "@/lib/useConfig";
import { micAvailable, transcribe, type SttLanguage } from "./stt";
import { stopSpeaking } from "./speak";
import { startWavRecorder, type WavRecorderHandle } from "./wavRecorder";

export interface UseVoiceOptions {
  /** The patient's language: sent to /api/stt with every clip. */
  language: SttLanguage;
  onFinalTranscript?: (text: string, source: "sarvam", englishGist?: string) => void;
}

/** Press-to-talk: record a clip, send it to /api/stt, hand back the transcript and its English gist. */
export function useVoice({ language, onFinalTranscript }: UseVoiceOptions) {
  const { data: config } = useConfig();
  const voiceOn = config?.voice === true;
  const supported = voiceOn && micAvailable();

  const [listening, setListening] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const languageRef = useRef(language);
  languageRef.current = language;
  const wavHandleRef = useRef<WavRecorderHandle | null>(null);
  const onFinalRef = useRef(onFinalTranscript);
  onFinalRef.current = onFinalTranscript;

  const stopListening = useCallback(() => {
    const handle = wavHandleRef.current;
    wavHandleRef.current = null;
    setListening(false);
    if (!handle) return;
    setTranscribing(true);
    void (async () => {
      try {
        const result = await transcribe(await handle.stop(), languageRef.current);
        const text = result.text?.trim();
        if (text) onFinalRef.current?.(text, "sarvam", result.english_gist || undefined);
      } catch (err) {
        setError(err instanceof Error && err.message.startsWith("stt-") ? err.message : "stt-failed");
      } finally {
        setTranscribing(false);
      }
    })();
  }, []);

  const startListening = useCallback(async () => {
    setError(null);
    if (!supported) {
      setError("unsupported");
      return;
    }
    stopListening();
    // The app's own voice must not be picked up as the patient's.
    stopSpeaking();
    try {
      wavHandleRef.current = await startWavRecorder();
      setListening(true);
    } catch (err) {
      const name = err instanceof Error ? err.name : "";
      setError(name === "NotAllowedError" ? "not-allowed" : "start-failed");
    }
  }, [supported, stopListening]);

  const toggleListening = useCallback(() => {
    if (listening) stopListening();
    else void startListening();
  }, [listening, startListening, stopListening]);

  useEffect(() => {
    return () => {
      wavHandleRef.current?.cancel();
      stopSpeaking();
    };
  }, []);

  return { voiceOn, supported, listening, transcribing, error, startListening, stopListening, toggleListening };
}
