import type { ConsultQuestion, PatientLang } from "./types";

/** What the patient sees and hears for a doctor's question: their own language when the server has
 *  it (Punjabi, Marathi), otherwise the Hindi text. `htmlLang` is the value for the lang attribute. */
export function questionIn(q: ConsultQuestion, lang: PatientLang): { text: string; htmlLang: "hi" | "pa" | "mr" } {
  if (lang === "pa" && q.text_pa) return { text: q.text_pa, htmlLang: "pa" };
  if (lang === "mr" && q.text_mr) return { text: q.text_mr, htmlLang: "mr" };
  return { text: q.text_hi, htmlLang: "hi" };
}
