// Text-to-speech helper: browser speechSynthesis (Hindi voice) or /api/tts in Sarvam mode.

let activeAudio: HTMLAudioElement | null = null;

function pickHindiVoice(synth: SpeechSynthesis): SpeechSynthesisVoice | null {
  const voices = synth.getVoices();
  return voices.find((v) => v.lang.toLowerCase().startsWith("hi")) ?? null;
}

export function stopSpeaking(): void {
  if (typeof window !== "undefined" && "speechSynthesis" in window) {
    window.speechSynthesis.cancel();
  }
  if (activeAudio) {
    activeAudio.pause();
    activeAudio = null;
  }
}

export interface SpeakResult {
  spoken: boolean;
  hasHindiVoice: boolean;
}

/** Wait for voices to populate, with a 1.5 s timeout. */
async function waitForVoices(synth: SpeechSynthesis): Promise<void> {
  if (synth.getVoices().length > 0) return;
  await new Promise<void>((resolve) => {
    const timer = setTimeout(resolve, 1500);
    const onChanged = () => {
      clearTimeout(timer);
      synth.removeEventListener("voiceschanged", onChanged);
      resolve();
    };
    synth.addEventListener("voiceschanged", onChanged);
  });
}

export async function speakWithBrowser(text: string): Promise<SpeakResult> {
  if (typeof window === "undefined" || !("speechSynthesis" in window)) {
    return { spoken: false, hasHindiVoice: false };
  }

  const synth = window.speechSynthesis;
  synth.cancel();

  await waitForVoices(synth);

  const hindiVoice = pickHindiVoice(synth);
  if (!hindiVoice) {
    return { spoken: false, hasHindiVoice: false };
  }

  return new Promise<SpeakResult>((resolve, reject) => {
    const utter = new SpeechSynthesisUtterance(text);
    utter.voice = hindiVoice;
    utter.lang = hindiVoice.lang || "hi-IN";
    utter.rate = 0.95;
    utter.onend = () => resolve({ spoken: true, hasHindiVoice: true });
    utter.onerror = (e) => {
      const ec = (e as SpeechSynthesisErrorEvent).error;
      // 'interrupted' and 'canceled' are benign (e.g. synth.cancel() called before end)
      if (ec === "interrupted" || ec === "canceled") {
        resolve({ spoken: false, hasHindiVoice: true });
      } else {
        reject(new Error(ec ?? "speech-error"));
      }
    };
    synth.speak(utter);
  });
}

export async function speak(
  text: string,
  mode: "free" | "sarvam" = "free"
): Promise<SpeakResult> {
  if (!text.trim()) return { spoken: false, hasHindiVoice: true };

  if (mode === "sarvam") {
    try {
      const res = await fetch("/api/tts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, lang: "hi-IN" }),
      });
      if (res.ok) {
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        stopSpeaking();
        await new Promise<void>((resolve, reject) => {
          const audio = new Audio(url);
          activeAudio = audio;
          audio.onended = () => {
            URL.revokeObjectURL(url);
            activeAudio = null;
            resolve();
          };
          audio.onerror = () => {
            URL.revokeObjectURL(url);
            activeAudio = null;
            resolve(); // non-fatal media error — fall through
          };
          // play() rejects with NotAllowedError when autoplay is blocked; propagate it
          audio.play().catch((err: unknown) => {
            URL.revokeObjectURL(url);
            activeAudio = null;
            reject(err);
          });
        });
        return { spoken: true, hasHindiVoice: true };
      }
    } catch (err) {
      // Re-throw autoplay-blocked errors so the caller can show the tap overlay
      if (err instanceof Error && err.name === "NotAllowedError") throw err;
      // Other errors (network, 5xx) fall back to browser TTS below
    }
  }

  return speakWithBrowser(text);
}
