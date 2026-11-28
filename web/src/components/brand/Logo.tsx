import { Link } from "react-router-dom";
import { cn } from "@/lib/utils";

/** The bridge (setu): an arc joining the patient (marigold) and the doctor (ink). */
export function LogoMark({ className = "w-9 h-9", inverted = false }: { className?: string; inverted?: boolean }) {
  return (
    <svg viewBox="0 0 64 64" className={className} aria-hidden="true">
      <rect width="64" height="64" rx="14" fill={inverted ? "#FFFFFF" : "#2B3FA0"} />
      <path
        d="M12 42 C 20 18, 44 18, 52 42"
        fill="none"
        stroke={inverted ? "#2B3FA0" : "#FFFFFF"}
        strokeWidth="5"
        strokeLinecap="round"
      />
      <circle cx="12" cy="44" r="5.5" fill="#F2A20C" />
      <circle cx="52" cy="44" r="5.5" fill={inverted ? "#2B3FA0" : "#FFFFFF"} />
    </svg>
  );
}

export function Logo({
  to = "/",
  inverted = false,
  compact = false,
  className,
}: {
  to?: string | null;
  inverted?: boolean;
  /** Hide the wordmark on small screens. */
  compact?: boolean;
  className?: string;
}) {
  const body = (
    <span className={cn("inline-flex items-center gap-2.5", className)}>
      <LogoMark inverted={inverted} />
      <span className={cn("flex-col leading-none", compact ? "hidden sm:flex" : "flex")}>
        <span className={cn("font-display text-[22px] leading-none", inverted ? "text-white" : "text-ink")}>
          लक्षण सेतु
        </span>
        <span className={cn("text-[12px] font-semibold tracking-wide", inverted ? "text-white/70" : "text-ink-muted")}>
          Lakshan Setu
        </span>
      </span>
    </span>
  );
  if (to === null) return body;
  return (
    <Link to={to} aria-label="Lakshan Setu home" className="rounded-lg">
      {body}
    </Link>
  );
}
