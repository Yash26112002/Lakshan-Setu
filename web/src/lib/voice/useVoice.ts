import { useCallback, useEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import type { ConfigResponse } from "@/lib/types";
import {
  isBrowserSttSupported,
  startBrowserStt,
  type BrowserSttHandle,
} from "./browserStt";
import { speak, stopSpeaking } from "./speak";
import { startWavRecorder, type WavRecorderHandle } from "./wavRecorder";

export interface UseVoiceOptions {
  onFinalTranscript?: (
    text: string,
    source: "browser" | "sarvam",
    englishGist?: string
  ) => void;
}

interface STTApiResponse {
  text: string;
  english_gist: string;
}

export function useVoice(options: UseVoiceOptions = {}) {
  const { data: config } = useQuery<ConfigResponse>({
    queryKey: ["config"],
    queryFn: () => api.get<ConfigResponse>("/config"),
    staleTime: 60_000,
  });

  const mode = config?.mode ?? "free";
  const supported = mode === "sarvam" ? true : isBrowserSttSupported();

  const [listening, setListening] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [interimText, setInterimText] = useState("");
  const [finalLines, setFinalLines] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [hasHindiVoice, setHasHindiVoice] = useState(true);

  // Stable refs so callbacks never go stale
  const modeRef = useRef(mode);
  modeRef.current = mode;
  const sttHandleRef = useRef<BrowserSttHandle | null>(null);
  const wavHandleRef = useRef<WavRecorderHandle | null>(null);
  const onFinalRef = useRef(options.onFinalTranscript);
  onFinalRef.current = options.onFinalTranscript;

  // ── Stop ────────────────────────────────────────────────────────────────────

  const stopListening = useCallback(() => {
    if (modeRef.current === "sarvam") {
      const handle = wavHandleRef.current;
      wavHandleRef.current = null;
      setListening(false);

      if (handle) {
        setInterimText("समझ रहे हैं...");
        void (async () => {
          try {
            const blob = await handle.stop();
            const form = new FormData();
            form.append("file", blob, "audio.wav");
            const res = await fetch("/api/stt", { method: "POST", body: form });
            if (res.ok) {
              const data = (await res.json()) as STTApiResponse;
              const text = data.text?.trim();
              if (text) {
                setFinalLines((prev) => [...prev, text]);
                onFinalRef.current?.(text, "sarvam", data.english_gist || undefined);
              }
            } else {
              setError(`stt-${res.status}`);
            }
          } catch {
            setError("stt-failed");
          } finally {
            setInterimText("");
          }
        })();
      }
      return;
    }

    // Browser mode
    sttHandleRef.current?.stop();
    sttHandleRef.current = null;
    setListening(false);
    setInterimText("");
  }, []);

  // ── Start ────────────────────────────────────────────────────────────────────

  const startListening = useCallback(async () => {
    setError(null);
    if (!supported) {
      setError("unsupported");
      return;
    }

    stopListening();

    if (modeRef.current === "sarvam") {
      try {
        const handle = await startWavRecorder();
        wavHandleRef.current = handle;
        setListening(true);
      } catch (err) {
        const name = err instanceof Error ? err.name : "";
        setError(name === "NotAllowedError" ? "not-allowed" : "start-failed");
      }
      return;
    }

    // Browser STT
    const handle = startBrowserStt({
      onInterim: (txt) => setInterimText(txt),
      onFinal: (txt) => {
        setInterimText("");
        setFinalLines((prev) => [...prev, txt]);
        onFinalRef.current?.(txt, "browser");
      },
      onError: (err) => {
        setError(err);
        setListening(false);
      },
      onEnd: () => {
        setListening(false);
        setInterimText("");
      },
    });

    if (handle) {
      sttHandleRef.current = handle;
      setListening(true);
    }
  }, [supported, stopListening]);

  const toggleListening = useCallback(() => {
    if (listening) {
      stopListening();
    } else {
      void startListening();
    }
  }, [listening, startListening, stopListening]);

  const speakText = useCallback(
    async (text: string) => {
      setSpeaking(true);
      try {
        const res = await speak(text, modeRef.current);
        setHasHindiVoice(res.hasHindiVoice);
      } finally {
        setSpeaking(false);
      }
    },
    [] // uses modeRef so safe with empty deps
  );

  const resetTranscript = useCallback(() => {
    setInterimText("");
    setFinalLines([]);
  }, []);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      sttHandleRef.current?.stop();
      wavHandleRef.current?.cancel();
      stopSpeaking();
    };
  }, []);

  return {
    config,
    mode,
    supported,
    listening,
    speaking,
    hasHindiVoice,
    interimText,
    finalLines,
    error,
    startListening,
    stopListening,
    toggleListening,
    speakText,
    stopSpeaking,
    resetTranscript,
  };
}
