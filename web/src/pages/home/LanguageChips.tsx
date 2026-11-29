import { liveLanguages } from "@/content/site";
import { cn } from "@/lib/utils";

/** "Live today" plus one chip per live language and a dashed "more coming" chip.
 *  Read from `liveLanguages`, so a new live language appears here with nothing else to edit.
 *  `inline`: label and chips share one wrapping row (hero). `stacked`: label above the chips. */
export function LanguageChips({
  size = "sm",
  layout = "inline",
  className,
}: {
  size?: "sm" | "lg";
  layout?: "inline" | "stacked";
  className?: string;
}) {
  const chip = size === "lg" ? "px-3.5 py-1.5 text-[15px]" : "px-3 py-1 text-[14px]";
  return (
    <div className={cn("flex flex-wrap items-center gap-x-3 gap-y-2.5", layout === "stacked" && "flex-col items-start", className)}>
      <p className="flex items-center gap-2 text-[14px] text-ink-muted">
        <span className="h-2 w-2 rounded-full bg-done" aria-hidden="true" />
        Live today
      </p>
      <ul className="flex flex-wrap items-center gap-2" aria-label="Languages live today">
        {liveLanguages.map((l) => (
          <li key={l.code} className={cn("rounded-full border border-line bg-paper", chip)}>
            <span lang={l.htmlLang} className="font-semibold text-ink">
              {l.native}
            </span>
            <span className="ml-2 text-ink-faint">{l.name}</span>
          </li>
        ))}
        <li className={cn("rounded-full border border-dashed border-ink-faint/60 text-ink-muted", chip)}>
          More regional languages coming
        </li>
      </ul>
    </div>
  );
}
