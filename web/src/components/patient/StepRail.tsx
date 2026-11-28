import { Check } from "lucide-react";
import { useT } from "@/i18n";
import { cn } from "@/lib/utils";

/** Where the patient is in the visit. Four real stages, so numbers are earned. */
export function StepRail({ current }: { current: number }) {
  const t = useT();
  const STEPS = t.app.steps;
  return (
    <ol className="flex items-center gap-1.5 sm:gap-3" aria-label={t.app.stepsLabel}>
      {STEPS.map((label, i) => {
        const done = i < current;
        const active = i === current;
        return (
          <li key={label} className="flex items-center gap-1.5 sm:gap-3">
            <span
              aria-current={active ? "step" : undefined}
              className={cn(
                "flex items-center gap-2 rounded-full py-1 pl-1 pr-3 text-[15px] font-semibold",
                active ? "bg-stamp text-white" : done ? "text-stamp" : "text-ink-faint"
              )}
            >
              <span
                className={cn(
                  "flex h-7 w-7 items-center justify-center rounded-full text-[14px] tabular",
                  active ? "bg-white text-stamp" : done ? "bg-stamp-soft text-stamp" : "bg-canvas text-ink-faint ring-1 ring-line"
                )}
              >
                {done ? <Check className="h-4 w-4" aria-hidden="true" /> : i + 1}
              </span>
              <span className={cn(!active && "hidden sm:inline")}>{label}</span>
            </span>
            {i < STEPS.length - 1 && <span aria-hidden="true" className="h-px w-4 bg-line sm:w-8" />}
          </li>
        );
      })}
    </ol>
  );
}
