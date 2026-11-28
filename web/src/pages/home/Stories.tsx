import { useState } from "react";
import { Pause, Play } from "lucide-react";
import { htmlLangOf, languageName, stories } from "@/content/site";
import { cn } from "@/lib/utils";
import { Container, Section, SectionHead } from "./Section";

export function Stories() {
  const [paused, setPaused] = useState(false);
  const loop = [...stories, ...stories];
  return (
    <Section id="stories" tone="paper">
      <Container>
        <SectionHead
          title="A morning in regional-language clinics"
          sub="Illustrative cases built from our phrase lists, not real patients. Scenes are AI-generated."
        />
        <button
          type="button"
          aria-pressed={paused}
          aria-label="Pause moving stories"
          onClick={() => setPaused((p) => !p)}
          className="mt-4 inline-flex items-center gap-2 rounded-full border border-line bg-paper px-3.5 py-1.5 text-[14px] font-semibold text-ink-muted hover:text-ink motion-reduce:hidden"
        >
          {paused ? <Play className="h-3.5 w-3.5" aria-hidden="true" /> : <Pause className="h-3.5 w-3.5" aria-hidden="true" />}
          {paused ? "Play" : "Pause"}
        </button>
      </Container>
      <div className="group mt-10 overflow-hidden [mask-image:linear-gradient(to_right,transparent,black_6%,black_94%,transparent)] motion-reduce:snap-x motion-reduce:overflow-x-auto">
        <ul
          className={cn(
            "flex w-max items-stretch gap-5 px-5 animate-marquee group-hover:[animation-play-state:paused] motion-reduce:animate-none",
            paused && "[animation-play-state:paused]"
          )}
        >
          {loop.map((s, i) => (
            <li
              key={`${s.said}-${i}`}
              aria-hidden={i >= stories.length}
              className="flex w-[340px] shrink-0 flex-col overflow-hidden rounded-[22px] border border-line bg-paper shadow-slip sm:w-[380px] motion-reduce:snap-start"
            >
              {s.photo && (
                <img
                  src={s.photo}
                  alt={s.alt}
                  width={640}
                  height={427}
                  loading="lazy"
                  decoding="async"
                  draggable={false}
                  className="aspect-[3/2] w-full object-cover"
                />
              )}
              <div className="flex flex-1 flex-col p-5">
                <p className="flex flex-wrap items-center gap-2 text-[14px] text-ink-muted">
                  <span className="rounded-full bg-canvas px-2.5 py-0.5 text-[13px] font-semibold text-ink ring-1 ring-line">
                    {languageName(s.language)}
                  </span>
                  <span>{s.place}</span>
                </p>
                <p className="mt-2 text-[14px] font-semibold text-ink-muted">{s.who}</p>
                <p lang={htmlLangOf(s.language)} className="mt-3 line-clamp-2 font-display text-[24px] leading-snug text-ink">
                  “<span className="hl">{s.said}</span>”
                </p>
                <p className="mt-3 line-clamp-3 text-[16px] leading-relaxed text-ink-muted">{s.happened}</p>
                <div className="mt-auto border-t border-line pt-4">
                  <p className="text-[15px]">
                    <span className="text-ink-muted">Doctor sees </span>
                    <span className="font-semibold text-ink">{s.doctorSaw}</span>
                  </p>
                </div>
              </div>
            </li>
          ))}
        </ul>
      </div>
    </Section>
  );
}
