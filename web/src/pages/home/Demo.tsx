import { Link } from "react-router-dom";
import { Play } from "lucide-react";
import { Button } from "@/components/ui/button";
import { site } from "@/content/site";
import { Container, Section, SectionHead } from "./Section";

export function Demo() {
  const id = site.demoYoutubeId.trim();
  return (
    <Section id="demo" tone="canvas">
      <Container className="grid items-center gap-12 lg:grid-cols-[0.85fr_1.15fr]">
        <div>
          <SectionHead
            title="Watch a full visit"
            sub="A patient speaks in their own regional language, the doctor asks a question, and the prescription comes back in their language with a PDF. Under three minutes."
          />
          <div className="mt-8 flex flex-wrap gap-3">
            <Button asChild size="lg">
              <Link to="/demo">Open live demo</Link>
            </Button>
            <Button asChild size="lg" variant="outline">
              <Link to="/patient">Try the kiosk</Link>
            </Button>
          </div>
        </div>
        <div className="relative aspect-video overflow-hidden rounded-[22px] border border-line bg-ink shadow-slip">
          {id ? (
            <iframe
              className="absolute inset-0 h-full w-full"
              src={`https://www.youtube-nocookie.com/embed/${id}?rel=0`}
              title="Lakshan Setu demo video"
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
              allowFullScreen
            />
          ) : (
            <div className="absolute inset-0 flex flex-col items-center justify-center gap-4 bg-stamp-deep p-8 text-center text-white">
              <span className="flex h-20 w-20 items-center justify-center rounded-full bg-white/10 ring-1 ring-white/30">
                <Play className="ml-1 h-9 w-9 fill-white" aria-hidden="true" />
              </span>
              <p className="font-display text-[28px]">Demo video coming soon</p>
              <p className="max-w-sm text-[16px] text-white/75">Meanwhile, the live split-screen demo shows the same visit.</p>
              {import.meta.env.DEV && (
                <p className="rounded-lg bg-white/10 px-3 py-1.5 text-[13px] text-white/80">
                  Add the YouTube id in web/src/content/site.ts
                </p>
              )}
            </div>
          )}
        </div>
      </Container>
    </Section>
  );
}
