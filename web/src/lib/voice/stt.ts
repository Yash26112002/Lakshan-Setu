import { authHeaders } from "@/lib/api";
import type { PatientLang } from "@/lib/types";

/** Patient languages, plus "en" for the doctor's dictation. */
export type SttLanguage = PatientLang | "en";

export interface SttResult {
  text: string;
  english_gist: string;
}

/** Whether this browser can open a microphone at all. */
export function micAvailable(): boolean {
  return typeof navigator !== "undefined" && !!navigator.mediaDevices?.getUserMedia;
}

/** Send one recorded clip to /api/stt. Throws an Error whose message is `stt-<status>` on failure. */
export async function transcribe(clip: Blob, language: SttLanguage): Promise<SttResult> {
  const form = new FormData();
  form.append("file", clip, "audio.wav");
  form.append("language", language);
  const res = await fetch("/api/stt", { method: "POST", headers: authHeaders(), body: form });
  if (!res.ok) throw new Error(`stt-${res.status}`);
  return (await res.json()) as SttResult;
}
