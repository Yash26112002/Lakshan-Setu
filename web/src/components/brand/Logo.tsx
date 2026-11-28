import { Link } from "react-router-dom";
import { cn } from "@/lib/utils";

/** The Lakshan Setu mark: a bridge arc over rising bars, joining patient and doctor. */
export function LogoMark({ className = "h-9 w-auto", inverted = false }: { className?: string; inverted?: boolean }) {
  return (
    <img
      src="/logo.png"
      alt=""
      aria-hidden="true"
      className={cn("object-contain", inverted && "rounded-lg bg-white p-0.5", className)}
    />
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
        <span lang="hi" className={cn("font-display text-[22px] leading-none", inverted ? "text-white" : "text-ink")}>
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
