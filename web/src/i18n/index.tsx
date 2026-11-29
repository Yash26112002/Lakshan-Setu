import { createContext, useContext, useMemo, type ReactNode } from "react";
import type { PatientLang } from "@/lib/types";
import { hi, type Strings } from "./hi";
import { mr } from "./mr";
import { pa } from "./pa";

/** Haryanvi (hr) patients read the Hindi strings. */
export function stringsFor(lang: PatientLang): Strings {
  return lang === "pa" ? pa : lang === "mr" ? mr : hi;
}

/** The `lang` attribute and font to use on screen: Haryanvi is written in Devanagari like Hindi
 *  (and `hr` would mean Croatian), Marathi is Devanagari too. */
export type HtmlLang = "hi" | "pa" | "mr";
export function htmlLangFor(lang: PatientLang): HtmlLang {
  return lang === "pa" ? "pa" : lang === "mr" ? "mr" : "hi";
}

interface LanguageValue {
  lang: PatientLang;
  setLang: (lang: PatientLang) => void;
}

const LanguageContext = createContext<LanguageValue>({ lang: "hi", setLang: () => {} });

export function LanguageProvider({
  lang,
  setLang,
  children,
}: LanguageValue & { children: ReactNode }) {
  const value = useMemo(() => ({ lang, setLang }), [lang, setLang]);
  return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>;
}

/** The patient's language and how to change it (the signup screen is the only place that does). */
export function useLanguage(): LanguageValue & { htmlLang: HtmlLang } {
  const { lang, setLang } = useContext(LanguageContext);
  return { lang, setLang, htmlLang: htmlLangFor(lang) };
}

/** Patient-facing strings in the current patient's language. */
export function useT(): Strings {
  return stringsFor(useContext(LanguageContext).lang);
}

export { En, EnglishHelpProvider, useEn, useEnglishHelp } from "./english";
export type { Strings };
