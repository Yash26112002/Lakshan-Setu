import { Link } from "react-router-dom";
import { Ear, Languages as LanguagesIcon, Play, Stethoscope } from "lucide-react";
import { Button } from "@/components/ui/button";
import { HeroSlip } from "./HeroSlip";
import { liveLanguages } from "@/content/site";
import { Container } from "./Section";

export function Hero() {
  return (
    <section className="scroll-mt-24 bg-paper">
      <Container className="grid items-center gap-14 py-14 lg:grid-cols-[1.02fr_0.98fr] lg:py-20">
        <div>
          <h1 className="font-display text-[42px] leading-[1.06] tracking-[-0.01em] text-ink sm:text-[58px]">
            Speak in your own language. The doctor reads it in English.
          </h1>
          <ul className="mt-5 flex flex-wrap gap-x-7 gap-y-1 font-display text-[22px] text-stamp sm:text-[26px]">
            {liveLanguages.map((l) => (
              <li key={l.code} lang={l.htmlLang}>
                {l.tagline}
              </li>
            ))}
          </ul>
          <p className="mt-6 max-w-[34rem] text-[19px] leading-relaxed text-ink-muted">
            Lakshan Setu is a voice kiosk for clinic waiting rooms. Patients describe their problem in their own regional
            language. The doctor gets one clear English page with the patient's own words beside every symptom, asks
            questions the patient hears in their language, and sends back medicine instructions the patient can listen to
            and download.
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
              Watch the demo
            </a>
          </div>
          <ul className="mt-10 flex flex-wrap gap-2.5 text-[14px] text-ink-muted">
            <li className="flex items-center gap-2 rounded-full border border-line bg-canvas px-3.5 py-1.5">
              <LanguagesIcon className="h-4 w-4 shrink-0 text-stamp" aria-hidden="true" />
              Built for regional languages
            </li>
            <li className="flex items-center gap-2 rounded-full border border-line bg-canvas px-3.5 py-1.5">
              <Ear className="h-4 w-4 shrink-0 text-stamp" aria-hidden="true" />
              Their own words stay beside every symptom
            </li>
            <li className="flex items-center gap-2 rounded-full border border-line bg-canvas px-3.5 py-1.5">
              <Stethoscope className="h-4 w-4 shrink-0 text-stamp" aria-hidden="true" />
              The doctor decides, the app never prescribes
            </li>
          </ul>
        </div>
        <div className="lg:self-center">
          <HeroSlip />
        </div>
      </Container>
    </section>
  );
}
