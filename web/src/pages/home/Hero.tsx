import { Link } from "react-router-dom";
import { Play } from "lucide-react";
import { Button } from "@/components/ui/button";
import { HeroSlip } from "./HeroSlip";
import { LanguageChips } from "./LanguageChips";
import { Container } from "./Section";

export function Hero() {
  return (
    <section className="scroll-mt-24 bg-paper">
      <Container className="grid items-center gap-14 py-16 lg:grid-cols-[1.05fr_0.95fr] lg:py-24">
        <div>
          <h1 className="font-display text-[44px] leading-[1.04] tracking-[-0.01em] text-ink sm:text-[54px] lg:text-[64px]">
            Speak in your own language. The doctor reads it in English.
          </h1>
          <p className="mt-6 max-w-[36rem] text-[18px] leading-relaxed text-ink-muted lg:text-[19px]">
            Lakshan Setu is a voice kiosk for clinic waiting rooms. Patients describe their problem in their own regional
            language. The doctor reads one clear English page, with the patient's own words beside every symptom, and the
            patient hears the prescription back in their language.
          </p>
          <div className="mt-8 flex flex-wrap items-center gap-3">
            <Button asChild size="lg">
              <Link to="/patient">Start as patient</Link>
            </Button>
            <Button asChild size="lg" variant="outline">
              <Link to="/doctor/login">Sign in as doctor</Link>
            </Button>
            <a
              href="#demo"
              className="ml-1 inline-flex items-center gap-2 rounded-lg px-2 py-2 text-[17px] font-semibold text-stamp hover:text-stamp-deep"
            >
              <Play className="h-4 w-4 fill-current" aria-hidden="true" />
              Watch a visit
            </a>
          </div>
          <LanguageChips className="mt-10" />
        </div>
        <div className="lg:self-center">
          <HeroSlip />
        </div>
      </Container>
    </section>
  );
}
