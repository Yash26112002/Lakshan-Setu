import { LANGUAGE_NAMES } from "@/lib/languages";
import type { PatientLang } from "@/lib/types";
import { cn } from "@/lib/utils";

/** Small pill showing which language a patient speaks. */
export function LanguageBadge({ language, className }: { language: PatientLang; className?: string }) {
  return (
    <span
      title={`Patient language: ${LANGUAGE_NAMES[language]}`}
      className={cn(
        "inline-flex items-center whitespace-nowrap rounded-full bg-canvas px-2 py-0.5 text-[12px] font-semibold text-ink-muted ring-1 ring-line",
        className
      )}
    >
      {LANGUAGE_NAMES[language]}
    </span>
  );
}
