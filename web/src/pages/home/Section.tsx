import { cn } from "@/lib/utils";

export function Container({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <div className={`mx-auto w-full max-w-[1200px] px-5 sm:px-8 ${className}`}>{children}</div>;
}

const TONES = {
  paper: "bg-paper",
  canvas: "bg-canvas",
  setu: "bg-setu text-white",
} as const;

/** Every homepage section uses this, so the vertical spacing is identical everywhere.
 *  Neighbouring sections must not share a tone; the dark (setu) band appears once. */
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
    <section id={id} className={cn("scroll-mt-24 py-20 lg:py-28", TONES[tone], className)}>
      {children}
    </section>
  );
}

/** Heading block. Whatever follows it starts at `mt-12`. */
export function SectionHead({ title, sub, onDark = false }: { title: string; sub?: string; onDark?: boolean }) {
  return (
    <div className="max-w-[40rem]">
      <h2 className={cn("font-display text-[32px] leading-[1.12] lg:text-[42px]", onDark ? "text-white" : "text-ink")}>{title}</h2>
      {sub && (
        <p className={cn("mt-4 max-w-[36rem] text-[18px] leading-relaxed lg:text-[19px]", onDark ? "text-white/80" : "text-ink-muted")}>
          {sub}
        </p>
      )}
    </div>
  );
}
