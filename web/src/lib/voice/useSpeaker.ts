import { useCallback, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import type { ConfigResponse } from "@/lib/types";
import { speak, stopSpeaking } from "./speak";

/** Speak Hindi prompts; remembers the last one and notices when autoplay is blocked. */
export function useSpeaker() {
  const { data: config } = useQuery<ConfigResponse>({
    queryKey: ["config"],
    queryFn: () => api.get<ConfigResponse>("/config"),
    staleTime: 60_000,
  });
  const mode = config?.mode ?? "free";
  const modeRef = useRef(mode);
  modeRef.current = mode;

  const [speaking, setSpeaking] = useState(false);
  const [blocked, setBlocked] = useState(false);
  const [noHindiVoice, setNoHindiVoice] = useState(false);
  const lastRef = useRef<string>("");

  const say = useCallback(async (text: string) => {
    if (!text.trim()) return;
    lastRef.current = text;
    setSpeaking(true);
    try {
      const res = await speak(text, modeRef.current);
      setBlocked(false);
      if (!res.hasHindiVoice) setNoHindiVoice(true);
    } catch {
      // Chrome refuses to speak before the person has touched the page.
      setBlocked(true);
    } finally {
      setSpeaking(false);
    }
  }, []);

  const replay = useCallback(() => say(lastRef.current), [say]);

  const stop = useCallback(() => {
    stopSpeaking();
    setSpeaking(false);
  }, []);

  return { say, replay, stop, speaking, blocked, noHindiVoice, lastText: () => lastRef.current };
}
