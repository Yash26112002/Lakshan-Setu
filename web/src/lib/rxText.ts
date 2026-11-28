import type { AdviceItem, PatientLang, Prescription, RxLine } from "./types";

/** Punjabi patients read and hear Punjabi; Hindi and Haryanvi patients read Hindi. */
export type RxLang = "hi" | "pa";

export const rxLang = (lang: PatientLang): RxLang => (lang === "pa" ? "pa" : "hi");

export const explainText = (i: RxLine, l: RxLang) => (l === "pa" ? i.explain_pa : i.explain_hi);
export const timingText = (i: RxLine, l: RxLang) => (l === "pa" ? i.timing_pa : i.timing_hi);
export const durationText = (i: RxLine, l: RxLang) => (l === "pa" ? i.duration_pa : i.duration_hi);
export const followUpText = (rx: Prescription, l: RxLang) => (l === "pa" ? rx.follow_up_pa : rx.follow_up_hi);

/** Custom advice has no Punjabi text without a Sarvam key: show the doctor's English instead. */
export const adviceText = (a: AdviceItem, l: RxLang) => (l === "pa" ? a.pa || a.en : a.hi);
