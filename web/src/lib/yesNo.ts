// Is a spoken or typed reply a "yes", a "no", or neither? Used by the kiosk's "download the slip?" question.
// Whole words only, after folding spelling variants (nukta, chandrabindu) so "हाँ", "हां" and "हा" match alike.
// A "no" wins over a "yes" ("नहीं चाहिए" contains "चाहिए"). Word lists for Punjabi and Marathi were written by
// an AI and are not checked by a native speaker (TODO verify); Hindi lists also serve Haryanvi patients.
import type { PatientLang } from "./types";

export type YesNo = "yes" | "no" | "unclear";

const fold = (s: string): string =>
  s
    .normalize("NFC")
    .toLowerCase()
    .replace(/ँ/g, "ं") // chandrabindu -> anusvara
    .replace(/[़਼]/g, "") // nukta
    .replace(/[^\p{L}\p{M}\p{N}\s]/gu, " ") // punctuation, including the danda
    .replace(/\s+/g, " ")
    .trim();

const set = (words: string[]): Set<string> => new Set(words.map(fold));

const NO_ALL = set(["no", "nope", "nah", "not", "dont", "don't", "नहीं", "नही", "ना", "मत", "ਨਹੀਂ", "ਨਹੀ", "ਨਾ", "ਨਾਂਹ", "नाही", "नको", "नका"]);

const YES_ALL = set([
  // English, and Hindi written in Latin letters (speech-to-text sometimes returns it)
  "yes", "yeah", "yep", "yup", "ok", "okay", "sure", "please", "download", "haan", "han", "haa", "ha", "ji", "theek", "thik",
]);
const YES_BY_LANGUAGE: Record<"hi" | "pa" | "mr", Set<string>> = {
  hi: set(["हाँ", "हां", "हा", "जी", "जीहाँ", "हांजी", "ठीक", "बिलकुल", "बिल्कुल", "जरूर", "चाहिए", "चाहता", "चाहती", "करो", "कीजिए", "दीजिए", "डाउनलोड", "सही"]),
  pa: set(["ਹਾਂ", "ਹਾਂਜੀ", "ਜੀ", "ਠੀਕ", "ਬਿਲਕੁਲ", "ਕਰੋ", "ਚਾਹੀਦਾ", "ਚਾਹੁੰਦਾ", "ਚਾਹੁੰਦੀ", "ਡਾਊਨਲੋਡ", "ਸਹੀ"]),
  mr: set(["होय", "हो", "हवे", "हवं", "हवी", "ठीक", "करा", "पाहिजे", "डाउनलोड", "बरं", "बरे"]),
};

/** Haryanvi patients read and speak Hindi-like words; everyone also gets the English and Latin-letter words. */
const group = (lang: PatientLang): "hi" | "pa" | "mr" => (lang === "pa" ? "pa" : lang === "mr" ? "mr" : "hi");

export function answerKind(text: string, lang: PatientLang): YesNo {
  const words = fold(text).split(" ").filter(Boolean);
  if (words.some((w) => NO_ALL.has(w))) return "no";
  // Hindi lists are also accepted for Punjabi and Marathi speakers (they often answer in Hindi), not the reverse.
  const yes = YES_BY_LANGUAGE[group(lang)];
  if (words.some((w) => YES_ALL.has(w) || yes.has(w) || (lang !== "hi" && lang !== "hr" && YES_BY_LANGUAGE.hi.has(w)))) {
    return "yes";
  }
  return "unclear";
}
