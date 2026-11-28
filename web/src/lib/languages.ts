import { languages } from "@/content/site";
import type { PatientLang } from "./types";

/** How the screens name each patient language. Derived from the one list in content/site.ts. */
export const LANGUAGE_NAMES = Object.fromEntries(languages.map((l) => [l.code, l.name])) as Record<PatientLang, string>;
