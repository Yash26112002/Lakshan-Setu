import { authHeaders } from "@/lib/api";
// Text-to-speech through /api/tts (Sarvam). Without a key, or if the call fails,
// nothing is spoken and the text simply stays on screen.
import type { PatientLang } from "@/lib/types";

let activeAudio: HTMLAudioElement | null = null;

export function stopSpeaking(): void {
  if (activeAudio) {
    activeAudio.pause();
    activeAudio = null;
  }
}

/** Speak `text` in `lang`. Resolves true when it was played to the end. Rejects with
 *  NotAllowedError when the browser blocks autoplay, so the caller can ask for a tap. */
export async function speak(text: string, lang: PatientLang): Promise<boolean> {
  if (!text.trim()) return false;
  let res: Response;
  try {
    res = await fetch("/api/tts", {
      method: "POST",
      headers: { "Content-Type": "application/json", ...authHeaders() },
      body: JSON.stringify({ text, lang }),
    });
  } catch {
    return false;
  }
  if (!res.ok) return false;

  const url = URL.createObjectURL(await res.blob());
  stopSpeaking();
  return new Promise<boolean>((resolve, reject) => {
    const audio = new Audio(url);
    activeAudio = audio;
    const finish = (played: boolean) => {
      URL.revokeObjectURL(url);
      if (activeAudio === audio) activeAudio = null;
      resolve(played);
    };
    audio.onended = () => finish(true);
    audio.onerror = () => finish(false);
    audio.play().catch((err: unknown) => {
      URL.revokeObjectURL(url);
      if (activeAudio === audio) activeAudio = null;
      if (err instanceof Error && err.name === "NotAllowedError") reject(err);
      else resolve(false);
    });
  });
}
