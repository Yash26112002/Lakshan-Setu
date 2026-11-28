import { cn } from "@/lib/utils";

export function Container({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <div className={`mx-auto w-full max-w-[1200px] px-5 sm:px-8 ${className}`}>{children}</div>;
}

const TONES = {
  paper: "bg-paper",
  canvas: "bg-canvas",
  stamp: "bg-stamp text-white",
} as const;

/** Every homepage section uses this, so the vertical spacing is identical everywhere.
 *  Neighbouring sections must not share a tone; the blue (stamp) band appears once. */
export function Section({
  id,
  tone,
  children,
  className,
}: {
  id?: string;
  tone: keyof typeof TONES;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <section id={id} className={cn("scroll-mt-24 py-16 lg:py-20", TONES[tone], className)}>
      {children}
    </section>
  );
}

/** Heading block. Whatever follows it starts at `mt-10`. */
export function SectionHead({ title, sub, onDark = false }: { title: string; sub?: string; onDark?: boolean }) {
  return (
    <div className="max-w-[40rem]">
      <h2 className={cn("font-display text-[32px] leading-[1.15] sm:text-[40px]", onDark ? "text-white" : "text-ink")}>{title}</h2>
      {sub && <p className={cn("mt-3 text-[17px] sm:text-[18px]", onDark ? "text-white/85" : "text-ink-muted")}>{sub}</p>}
    </div>
  );
}
