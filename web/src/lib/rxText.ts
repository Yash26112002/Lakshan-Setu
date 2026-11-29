import type { AdviceItem, PatientLang, Prescription, RxLine } from "./types";

/** Punjabi and Marathi patients read and hear their own language; Hindi and Haryanvi patients read Hindi. */
export type RxLang = "hi" | "pa" | "mr";

export const rxLang = (lang: PatientLang): RxLang => (lang === "pa" ? "pa" : lang === "mr" ? "mr" : "hi");

export const rxLanguageName = (l: RxLang): string => (l === "pa" ? "Punjabi" : l === "mr" ? "Marathi" : "Hindi");

export const explainText = (i: RxLine, l: RxLang) => (l === "pa" ? i.explain_pa : l === "mr" ? i.explain_mr : i.explain_hi);
export const timingText = (i: RxLine, l: RxLang) => (l === "pa" ? i.timing_pa : l === "mr" ? i.timing_mr : i.timing_hi);
export const durationText = (i: RxLine, l: RxLang) => (l === "pa" ? i.duration_pa : l === "mr" ? i.duration_mr : i.duration_hi);
export const followUpText = (rx: Prescription, l: RxLang) =>
  l === "pa" ? rx.follow_up_pa : l === "mr" ? rx.follow_up_mr : rx.follow_up_hi;

/** Custom advice has no Punjabi or Marathi text without a Sarvam key: show the doctor's English instead. */
export const adviceText = (a: AdviceItem, l: RxLang) => (l === "pa" ? a.pa || a.en : l === "mr" ? a.mr || a.en : a.hi);
