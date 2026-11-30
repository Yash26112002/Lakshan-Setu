import { Link } from "react-router-dom";
import { Play } from "lucide-react";
import { Button } from "@/components/ui/button";
import { sectionPhotos, site } from "@/content/site";
import { useDemoEnabled } from "@/lib/useDoctor";
import { Container, Section, SectionHead } from "./Section";

export function Demo() {
  const id = site.demoYoutubeId.trim();
  // The live demo signs in as the demo doctor, which is switched off in production: then nothing links to it.
  const demoOn = useDemoEnabled() === true;
  const poster = sectionPhotos.demoPoster;
  return (
    <Section id="demo" tone="paper">
      <Container className="grid items-center gap-12 lg:grid-cols-[0.85fr_1.15fr]">
        <div className="max-w-[36rem]">
          <SectionHead
            title="See a full visit"
            sub="A patient speaks in their own language, the doctor asks a question, and the prescription comes back in the patient's language with a PDF."
          />
          <div className="mt-8 flex flex-wrap gap-3">
            {demoOn && (
              <Button asChild size="lg">
                <Link to="/demo">Open the live demo</Link>
              </Button>
            )}
            <Button asChild size="lg" variant={demoOn ? "outline" : "default"}>
              <Link to="/patient">Try the kiosk</Link>
            </Button>
          </div>
        </div>
        <div className="relative aspect-video overflow-hidden rounded-[20px] border border-line shadow-lift">
          {id ? (
            <iframe
              className="absolute inset-0 h-full w-full"
              src={`https://www.youtube-nocookie.com/embed/${id}?rel=0`}
              title="Lakshan Setu: a full visit"
              allow="accelerometer; encrypted-media; picture-in-picture"
              allowFullScreen
              // The site's own policy sends no referrer to other sites; YouTube refuses to play an embed that sends
              // none (error 153). Only this frame is allowed to tell YouTube which site it is on.
              referrerPolicy="strict-origin-when-cross-origin"
              loading="lazy"
            />
          ) : poster.src ? (
            demoOn ? (
              <Link to="/demo" aria-label="Open the live demo" className="group absolute inset-0 block">
                <img src={poster.src} alt={poster.alt} width={1600} height={900} loading="lazy" decoding="async" className="h-full w-full object-cover" />
                <span className="absolute left-1/2 top-1/2 flex h-[72px] w-[72px] -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full bg-paper/90 transition-colors group-hover:bg-paper">
                  <Play className="ml-1 h-7 w-7 fill-setu text-setu" aria-hidden="true" />
                </span>
                <span className="absolute bottom-4 left-4 rounded-full bg-setu/90 px-4 py-2 text-[15px] font-semibold text-white">
                  Open the live demo
                </span>
              </Link>
            ) : (
              <img src={poster.src} alt={poster.alt} width={1600} height={900} loading="lazy" decoding="async" className="h-full w-full object-cover" />
            )
          ) : !demoOn ? null : (
            <Link
              to="/demo"
              aria-label="Open the live demo"
              className="group absolute inset-0 flex flex-col items-center justify-center gap-2 bg-setu p-4 text-center text-white focus-visible:outline-offset-[-6px] sm:gap-4 sm:p-10"
            >
              <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full border-2 sm:h-[76px] sm:w-[76px] border-white/30 bg-white/10 transition-colors group-hover:bg-white/20">
                <Play className="ml-0.5 h-5 w-5 fill-current sm:ml-1 sm:h-[30px] sm:w-[30px]" aria-hidden="true" />
              </span>
              <span className="font-display text-[24px] leading-tight sm:text-[30px]">See a full visit, live</span>
              <span className="hidden max-w-[26rem] text-[16px] leading-relaxed text-white/80 sm:block">
                The patient's kiosk and the doctor's screen side by side, running in your browser.
              </span>
              <span className="text-[14px] font-semibold text-marigold">Open the live demo</span>
            </Link>
          )}
        </div>
      </Container>
    </Section>
  );
}
