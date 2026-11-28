import { MapPin } from "lucide-react";
import { htmlLangOf, languageName, sectionPhotos } from "@/content/site";
import type { LangCode } from "@/content/site";
import { Container, Section, SectionHead } from "./Section";

const PROBLEMS: Array<{ phrase: string; language: LangCode; title: string; body: string }> = [
  {
    phrase: "जी उचटना",
    language: "hr",
    title: "The doctor is new to the village. The phrase is not.",
    body: "A new doctor hears a phrase they have never met. It can mean no appetite, nausea or low mood. The app keeps the patient's own words and tells the doctor it can mean more than one thing.",
  },
  {
    phrase: "ਸਿਰ ਭਾਰਾ ਲੱਗਦਾ ਹੈ",
    language: "pa",
    title: "Villagers describe how it feels, not the medical name",
    body: "A doctor trained in another state hears everyday words, not textbook ones. The app keeps the patient's exact words beside a clear English term, so the doctor can judge.",
  },
  {
    phrase: "दवाई कब खानी है?",
    language: "hi",
    title: "Medicines leave unexplained",
    body: "The doctor writes in English. The patient hears every medicine read aloud in their own language and gets a slip with morning, afternoon and night marked.",
  },
];

export function Problem() {
  const photo = sectionPhotos.reach;
  return (
    <Section id="problem" tone="canvas">
      <Container>
        <SectionHead
          title="What gets lost in a two-minute consult"
          sub="Clinic visits are short, and the doctor and patient do not always share a language. Three things slip through most often."
        />
        <div className="mt-10 grid gap-6 md:grid-cols-3">
          {PROBLEMS.map((p) => (
            <article key={p.title} className="h-full rounded-[22px] border border-line bg-paper p-6 shadow-slip lg:p-8">
              <p lang={htmlLangOf(p.language)} className="font-display text-[28px] leading-snug text-ink">
                <span className="hl">{p.phrase}</span>
              </p>
              <p className="mt-3">
                <span className="rounded-full bg-canvas px-2.5 py-0.5 text-[13px] font-semibold text-ink ring-1 ring-line">
                  {languageName(p.language)}
                </span>
              </p>
              <h3 className="mt-4 text-[21px] font-bold text-ink">{p.title}</h3>
              <p className="mt-2 text-[16px] leading-relaxed text-ink-muted">{p.body}</p>
            </article>
          ))}
        </div>

        {/* Care that reaches the village: text left, photo right (or a full-width panel with no photo) */}
        <div
          className={
            photo.src
              ? "mt-10 grid items-center gap-8 rounded-[22px] border border-line bg-paper p-6 shadow-slip lg:grid-cols-2 lg:p-8"
              : "mt-10 rounded-[22px] border border-line border-l-4 border-l-marigold bg-paper p-6 shadow-slip lg:p-8"
          }
        >
          <div className="flex gap-4">
            {!photo.src && <MapPin className="mt-1 h-6 w-6 shrink-0 text-marigold-deep" aria-hidden="true" />}
            <div className="max-w-[32rem]">
              <h3 className="text-[22px] font-bold text-ink">Care that reaches the village</h3>
              <p className="mt-2 text-[17px] leading-relaxed text-ink-muted">
                The patient does not have to be in the same room. From a village health post or a phone, they say what is wrong in
                their own language. The doctor, at a clinic far away, reads a clear English history, asks questions the patient
                hears in their own language, and sends back a prescription they can hear and download.
              </p>
            </div>
          </div>
          {photo.src && (
            <img
              src={photo.src}
              alt={photo.alt}
              width={960}
              height={640}
              loading="lazy"
              decoding="async"
              className="aspect-[3/2] w-full rounded-[22px] border border-line object-cover"
            />
          )}
        </div>
      </Container>
    </Section>
  );
}
