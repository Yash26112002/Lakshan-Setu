import { Plus } from "lucide-react";
import { faq, liveLanguageList } from "@/content/site";
import { Container, Section, SectionHead } from "./Section";

export function Faq() {
  const live = liveLanguageList();
  return (
    <Section id="faq" tone="paper">
      <Container className="grid gap-12 lg:grid-cols-[0.8fr_1.2fr]">
        <SectionHead title="Questions people ask" sub="Short answers for patients, doctors and clinics." />
        <div className="border-t border-line">
          {faq.map((item) => (
            <details key={item.q} className="group border-b border-line py-5">
              <summary className="flex cursor-pointer list-none items-center justify-between gap-6 text-[18px] font-semibold text-ink [&::-webkit-details-marker]:hidden">
                {item.q}
                <Plus
                  className="h-5 w-5 shrink-0 text-ink-faint transition-transform group-open:rotate-45 motion-reduce:transition-none motion-reduce:group-open:rotate-0"
                  strokeWidth={1.75}
                  aria-hidden="true"
                />
              </summary>
              <p className="mt-2 max-w-[60ch] text-[16px] leading-relaxed text-ink-muted">{item.a.replace("{LIVE}", live)}</p>
            </details>
          ))}
        </div>
      </Container>
    </Section>
  );
}
