import { Languages } from "lucide-react";
import { useEnglishHelp } from "@/i18n";
import { cn } from "@/lib/utils";

/** Switches the small English help lines on or off, on every kiosk screen. */
export function EnglishToggle() {
  const { on, toggle } = useEnglishHelp();
  return (
    <button
      type="button"
      onClick={toggle}
      aria-pressed={on}
      aria-label="Show English help"
      className={cn(
        "inline-flex h-10 items-center gap-1.5 rounded-full px-3 text-[15px] font-semibold transition-colors",
        on ? "bg-stamp-soft text-stamp" : "text-ink-muted hover:bg-canvas hover:text-ink"
      )}
    >
      <Languages className="h-[18px] w-[18px]" strokeWidth={1.75} aria-hidden="true" />
      <span lang="en" className="hidden md:inline">English</span>
      <span lang="en" className="md:hidden" aria-hidden="true">EN</span>
    </button>
  );
}
