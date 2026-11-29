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

// English help lines. Shown under the patient's language, never read aloud.
const FOOD_EN: Record<string, string> = {
  before_food: "before food",
  after_food: "after food",
  with_food: "with food",
  empty_stomach: "on an empty stomach",
};
const COUNTED_FORMS = new Set(["tablet", "capsule", "drop"]);

function doseEnglish(item: RxLine): string {
  const form = (item.form || "").trim().toLowerCase().replace(/s$/, "");
  const raw = (item.dose_count || "").trim();
  const ml = raw.match(/^(\d+(?:\.\d+)?)\s*ml$/i);
  const count = ml ? `${ml[1]} ml` : raw === "1.5" ? "1½" : raw;
  if (!form) return count;
  if (ml) return `${count} ${form}`;
  if (!COUNTED_FORMS.has(form)) return form; // "cream", "injection": the number adds nothing
  return `${count || "1"} ${count === "1" || count === "" ? form : `${form}s`}`;
}

function joinTimes(times: string[]): string {
  if (times.length <= 1) return times.join("");
  return `${times.slice(0, -1).join(", ")} and ${times[times.length - 1]}`;
}

/** One English line for a medicine, built from the doctor's own entries,
 *  e.g. "1 tablet, morning and night, after food, for 3 days". */
export function englishLine(item: RxLine): string {
  const times = (["morning", "afternoon", "night"] as const).filter((k) => item.slots[k]);
  const parts = [
    doseEnglish(item),
    joinTimes(times),
    FOOD_EN[item.timing] ?? "",
    item.duration_en ? `for ${item.duration_en}` : "",
  ].filter(Boolean);
  return parts.join(", ");
}

export const followUpEnglish = (rx: Prescription): string => {
  const n = rx.follow_up_days;
  return n ? `Show the doctor again after ${n} ${n === 1 ? "day" : "days"}.` : "";
};
