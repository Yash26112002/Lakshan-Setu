// Web Speech API wrapper for Hindi / Haryanvi (hi-IN).
// Works in Chrome and Edge on localhost or HTTPS.

interface SpeechRecognitionAlternativeLike {
  transcript: string;
  confidence: number;
}

interface SpeechRecognitionResultLike {
  isFinal: boolean;
  length: number;
  [index: number]: SpeechRecognitionAlternativeLike;
}

interface SpeechRecognitionResultListLike {
  length: number;
  [index: number]: SpeechRecognitionResultLike;
}

interface SpeechRecognitionEventLike extends Event {
  resultIndex: number;
  results: SpeechRecognitionResultListLike;
}

interface SpeechRecognitionErrorEventLike extends Event {
  error: string;
  message?: string;
}

interface SpeechRecognitionLike extends EventTarget {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  onresult: ((ev: SpeechRecognitionEventLike) => void) | null;
  onerror: ((ev: SpeechRecognitionErrorEventLike) => void) | null;
  onend: (() => void) | null;
  start(): void;
  stop(): void;
  abort(): void;
}

type SpeechRecognitionCtor = new () => SpeechRecognitionLike;

function getSpeechRecognitionCtor(): SpeechRecognitionCtor | null {
  if (typeof window === "undefined") return null;
  const w = window as unknown as {
    SpeechRecognition?: SpeechRecognitionCtor;
    webkitSpeechRecognition?: SpeechRecognitionCtor;
  };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
}

export function isBrowserSttSupported(): boolean {
  return getSpeechRecognitionCtor() !== null;
}

export interface BrowserSttCallbacks {
  /** BCP-47 language, default hi-IN. Doctors dictate in en-IN. */
  lang?: string;
  /** Keep listening across pauses (default true). */
  continuous?: boolean;
  onInterim?: (text: string) => void;
  onFinal?: (text: string) => void;
  onError?: (errorCode: string) => void;
  onEnd?: () => void;
}

export interface BrowserSttHandle {
  stop: () => void;
}

export function startBrowserStt(callbacks: BrowserSttCallbacks): BrowserSttHandle | null {
  const Ctor = getSpeechRecognitionCtor();
  if (!Ctor) {
    callbacks.onError?.("unsupported");
    return null;
  }

  const recognition = new Ctor();
  recognition.lang = callbacks.lang ?? "hi-IN";
  recognition.interimResults = true;
  recognition.continuous = callbacks.continuous ?? true;

  let stoppedManually = false;

  recognition.onresult = (event: SpeechRecognitionEventLike) => {
    let interim = "";
    let finalChunk = "";

    for (let i = event.resultIndex; i < event.results.length; i++) {
      const res = event.results[i];
      const text = res[0]?.transcript ?? "";
      if (res.isFinal) {
        finalChunk += text;
      } else {
        interim += text;
      }
    }

    if (interim.trim()) {
      callbacks.onInterim?.(interim.trim());
    }
    if (finalChunk.trim()) {
      callbacks.onInterim?.("");
      callbacks.onFinal?.(finalChunk.trim());
    }
  };

  recognition.onerror = (event: SpeechRecognitionErrorEventLike) => {
    // Ignore benign no-speech / aborted when stopping manually
    if (stoppedManually && event.error === "aborted") return;
    callbacks.onError?.(event.error || "unknown");
  };

  recognition.onend = () => {
    callbacks.onEnd?.();
  };

  try {
    recognition.start();
  } catch {
    callbacks.onError?.("start-failed");
    return null;
  }

  return {
    stop: () => {
      stoppedManually = true;
      try {
        recognition.stop();
      } catch {
        // already stopped
      }
    },
  };
}
