import { useState } from "react";
import { Link } from "react-router-dom";
import * as Tabs from "@radix-ui/react-tabs";
import { ClipboardList } from "lucide-react";
import { htmlLangOf, languageCompare, liveLanguages } from "@/content/site";
import { cn } from "@/lib/utils";
import { Container, Section, SectionHead } from "./Section";
import { LanguageChips } from "./LanguageChips";

/** One example card, one language at a time. The only place a meaning is shown across languages. */
export function Languages() {
  const [exampleId, setExampleId] = useState(languageCompare[0].id);
  const [langCode, setLangCode] = useState<string>(liveLanguages[0]?.code ?? "hi");

  const example = languageCompare.find((e) => e.id === exampleId) ?? languageCompare[0];
  const available = liveLanguages.filter((l) => example.phrases[l.code as keyof typeof example.phrases]);
  // Keep the chosen language when this example has a phrase for it, otherwise the first available.
  const active = available.find((l) => l.code === langCode) ?? available[0];
  const phrase = active ? example.phrases[active.code as keyof typeof example.phrases] : undefined;

  return (
    <Section id="languages" tone="canvas">
      <Container>
        <SectionHead
          title="Built for regional languages"
          sub="Patients speak the way they speak at home. The doctor always reads the same short English line."
        />
        <div className="mt-12 grid grid-cols-1 gap-10 lg:grid-cols-12 lg:gap-12">
          <div className="min-w-0 lg:col-span-5">
            <LanguageChips size="lg" layout="stacked" />
            <p className="mt-6 max-w-[30rem] text-[15px] leading-relaxed text-ink-muted">
              A language goes live only when its phrase list, voice and medicine instructions work end to end.
            </p>
            <p className="mt-3 max-w-[30rem] text-[15px] leading-relaxed text-ink-muted">
              Phrase lists are still being reviewed by native speakers. Until then, the doctor's screen marks each phrase as
              unverified.
            </p>
            <Link to="/eval" className="mt-5 inline-block text-[15px] font-semibold text-stamp hover:underline">
              See the accuracy report
            </Link>
          </div>

          <div className="min-w-0 lg:col-span-7">
            <div className="rounded-[20px] border border-line bg-paper p-5 shadow-slip lg:p-7">
              <div className="flex items-center gap-3">
                <span className="shrink-0 text-[14px] text-ink-faint">Example</span>
                <div className="flex min-w-0 gap-2 overflow-x-auto pb-1" role="group" aria-label="Choose an example">
                  {languageCompare.map((e) => (
                    <button
                      key={e.id}
                      type="button"
                      aria-pressed={e.id === example.id}
                      onClick={() => setExampleId(e.id)}
                      className={cn(
                        "shrink-0 rounded-full px-3.5 py-1.5 text-[14px] font-semibold transition-colors",
                        e.id === example.id ? "bg-ink text-white" : "bg-canvas text-ink-muted hover:text-ink"
                      )}
                    >
                      {e.label}
                    </button>
                  ))}
                </div>
              </div>

              <Tabs.Root value={active?.code} onValueChange={setLangCode} className="mt-6">
                <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
                  <span className="text-[14px] text-ink-faint">Patient says in</span>
                  <Tabs.List aria-label="Language" className="flex flex-wrap gap-x-5 gap-y-1">
                    {available.map((l) => (
                      <Tabs.Trigger
                        key={l.code}
                        value={l.code}
                        lang={l.htmlLang}
                        className={cn(
                          "border-b-2 border-transparent pb-1 text-[16px] font-semibold text-ink-muted transition-colors hover:text-ink",
                          "data-[state=active]:border-marigold data-[state=active]:text-ink"
                        )}
                      >
                        {l.native}
                      </Tabs.Trigger>
                    ))}
                  </Tabs.List>
                </div>
                {available.map((l) => (
                  <Tabs.Content key={l.code} value={l.code} className="mt-4 animate-fade-in motion-reduce:animate-none">
                    <p
                      lang={htmlLangOf(l.code)}
                      className="rounded-[14px] bg-canvas p-6 font-display text-[24px] leading-[1.4] text-ink sm:text-[28px]"
                    >
                      “<span className="hl">{example.phrases[l.code as keyof typeof example.phrases]}</span>”
                    </p>
                  </Tabs.Content>
                ))}
              </Tabs.Root>
              {!phrase && <p className="mt-4 text-[15px] text-ink-muted">No phrase for this example yet.</p>}

              <div className="mt-4 rounded-[14px] bg-setu px-5 py-4 text-white">
                <p className="flex items-center gap-2 text-[13px] text-white/65">
                  <ClipboardList className="h-4 w-4 text-marigold" strokeWidth={1.75} aria-hidden="true" />
                  Doctor sees
                </p>
                <ul className="mt-2 flex flex-col gap-1">
                  {example.doctor.map((line) => (
                    <li key={line} className="text-[18px] font-semibold leading-snug">
                      {line}
                    </li>
                  ))}
                </ul>
                {example.mayMean && <p className="mt-2 text-[15px] text-white/80">{example.mayMean}</p>}
              </div>
              <p className="mt-3 text-[14px] text-ink-faint">Switch the language: the doctor's line stays the same.</p>
            </div>
          </div>
        </div>
      </Container>
    </Section>
  );
}
