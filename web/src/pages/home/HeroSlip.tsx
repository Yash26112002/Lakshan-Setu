import { useEffect, useState } from "react";
import { useReducedMotion } from "framer-motion";
import { Check, Mic } from "lucide-react";
import { heroExamples } from "@/content/site";
import { cn } from "@/lib/utils";

function Highlighted({ text, match, animate }: { text: string; match: string; animate: boolean }) {
  const at = text.indexOf(match);
  if (at < 0) return <>{text}</>;
  return (
    <>
      {text.slice(0, at)}
      <span className={cn("hl", animate && "hl-sweep")}>{match}</span>
      {text.slice(at + match.length)}
    </>
  );
}

/** The hero's one moving part: a patient phrase crossing the bridge to the doctor's screen. */
export function HeroSlip() {
  const reduce = useReducedMotion();
  const [idx, setIdx] = useState(0);
  const [paused, setPaused] = useState(false);
  const ex = heroExamples[idx];

  useEffect(() => {
    if (reduce || paused) return;
    const t = window.setTimeout(() => setIdx((i) => (i + 1) % heroExamples.length), 5600);
    return () => window.clearTimeout(t);
  }, [idx, paused, reduce]);

  return (
    <figure
      className="relative"
      onMouseEnter={() => setPaused(true)}
      onMouseLeave={() => setPaused(false)}
      onFocus={() => setPaused(true)}
      onBlur={() => setPaused(false)}
    >
      <div className="overflow-hidden rounded-[28px] border border-line bg-paper shadow-lift">
        {/* Patient side */}
        <div className="px-7 pb-6 pt-5 sm:px-9">
          <div className="flex items-center justify-between text-[14px] text-ink-muted">
            <span className="inline-flex items-center gap-2 font-semibold">
              <span className="inline-flex h-7 w-7 items-center justify-center rounded-full bg-marigold text-ink">
                <Mic className="h-3.5 w-3.5" aria-hidden="true" />
              </span>
              Patient at the kiosk
            </span>
            <span className="tabular font-bold text-ink">Token #{14 + idx}</span>
          </div>

          <p key={`said-${idx}`} lang="hi" className="mt-5 font-display text-[30px] leading-[1.35] text-ink sm:text-[36px]">
            <Highlighted text={ex.said} match={ex.match} animate={!reduce} />
          </p>

          <div className="mt-4 min-h-[64px]">
            {ex.asked ? (
              <div key={`ask-${idx}`} className="flex flex-col gap-2 text-[15px]">
                <p lang="hi" className="text-ink-muted">
                  <span className="font-semibold text-ink">The app asks once: </span>
                  {ex.asked}
                </p>
                <span
                  lang="hi"
                  className="inline-flex w-fit items-center gap-1.5 rounded-full border border-marigold/50 bg-marigold-soft px-3 py-1 font-semibold text-marigold-deep"
                >
                  <Check className="h-4 w-4" aria-hidden="true" />
                  {ex.answer}
                </span>
              </div>
            ) : (
              <p className="text-[15px] text-ink-muted">Matched in the lexicon without needing a question.</p>
            )}
          </div>
        </div>

        {/* The bridge */}
        <svg viewBox="0 0 400 40" preserveAspectRatio="none" className="block h-10 w-full bg-paper" aria-hidden="true">
          <path d="M14 34 C 120 2, 280 2, 386 34" fill="none" stroke="#2B3FA0" strokeWidth="2" strokeDasharray="5 6" />
          <circle cx="14" cy="34" r="5" fill="#F2A20C" />
          <circle cx="386" cy="34" r="5" fill="#2B3FA0" />
        </svg>

        {/* Doctor side */}
        <div className="bg-canvas px-7 pb-7 pt-4 sm:px-9">
          <p className="text-[14px] font-semibold text-ink-muted">On the doctor's screen</p>
          <div key={`doc-${idx}`} className="mt-2 flex flex-wrap items-center gap-3">
            <p className={cn("text-[24px] font-semibold leading-snug", ex.tone === "urgent" ? "text-alert" : "text-ink")}>
              {ex.doctor}
            </p>
            {ex.tone === "urgent" && (
              <span className="-rotate-3 rounded-md border-2 border-alert px-2 py-0.5 text-[13px] font-bold text-alert">
                See first
              </span>
            )}
          </div>
          <p lang="hi" className="mt-1 text-[15px] text-ink-muted">
            Patient's words kept beside it: <span className="hl text-ink">{ex.match}</span>
          </p>
        </div>
      </div>

      <figcaption className="mt-4 flex items-center justify-between gap-4 px-1 text-[14px] text-ink-muted">
        <span>Real phrases from our Haryanvi lexicon</span>
        <span className="flex gap-1.5" role="tablist" aria-label="Examples">
          {heroExamples.map((e, i) => (
            <button
              key={e.match}
              type="button"
              role="tab"
              aria-selected={i === idx}
              aria-label={`Example ${i + 1}`}
              onClick={() => setIdx(i)}
              className={cn(
                "h-2.5 rounded-full transition-all",
                i === idx ? "w-7 bg-stamp" : "w-2.5 bg-line hover:bg-ink-faint"
              )}
            />
          ))}
        </span>
      </figcaption>
    </figure>
  );
}
