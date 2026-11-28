import { useCallback, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { configQuery } from "@/lib/useConfig";
import type { PatientLang } from "@/lib/types";
import { speak, stopSpeaking } from "./speak";

/** Speak prompts in the patient's language; remembers the last one and notices when autoplay is blocked.
 *  `say(text, lang)` can override the language for text that is not in the patient's own
 *  (for example a Hindi prescription read to a Punjabi patient). */
export function useSpeaker(language: PatientLang) {
  const queryClient = useQueryClient();
  const languageRef = useRef(language);
  languageRef.current = language;

  const [speaking, setSpeaking] = useState(false);
  const [blocked, setBlocked] = useState(false);
  const lastRef = useRef<{ text: string; lang: PatientLang } | null>(null);

  const say = useCallback(
    async (text: string, lang?: PatientLang) => {
      if (!text.trim()) return;
      const spokenLang = lang ?? languageRef.current;
      lastRef.current = { text, lang: spokenLang };
      // No Sarvam key: the text stays on screen and nothing is requested.
      const { voice } = await queryClient.ensureQueryData(configQuery);
      if (!voice) return;
      setSpeaking(true);
      try {
        await speak(text, spokenLang);
        setBlocked(false);
      } catch {
        // Chrome refuses to play audio before the person has touched the page.
        setBlocked(true);
      } finally {
        setSpeaking(false);
      }
    },
    [queryClient]
  );

  const replay = useCallback(async () => {
    const last = lastRef.current;
    if (last) await say(last.text, last.lang);
  }, [say]);

  const stop = useCallback(() => {
    stopSpeaking();
    setSpeaking(false);
  }, []);

  return { say, replay, stop, speaking, blocked };
}
