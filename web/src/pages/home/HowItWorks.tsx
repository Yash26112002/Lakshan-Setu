import { sectionPhotos } from "@/content/site";
import { Container, Section, SectionHead } from "./Section";

const STEPS: Array<{ lane: "patient" | "doctor"; title: string; body: string }> = [
  {
    lane: "patient",
    title: "Chooses a language and gives name and age",
    body: "Language buttons are written in each language's own script, and every prompt is read aloud. No app to install, no phone number.",
  },
  {
    lane: "patient",
    title: "Describes the problem by voice",
    body: "They speak the way they would at home and get a token number. Their words appear on screen, along with the points noted for the doctor.",
  },
  {
    lane: "doctor",
    title: "Reads one clear English page",
    body: "Each symptom shows how long and how bad, with the patient's own words highlighted beside it. Phrases that can mean more than one thing are flagged.",
  },
  {
    lane: "doctor",
    title: "Asks a question",
    body: "They pick a ready-made question, or type or dictate one in English. The patient sees it and hears it in their own language.",
  },
  {
    lane: "patient",
    title: "Answers with a tap or by voice",
    body: "Large answer buttons, or a short spoken reply. The doctor reads the answer in English.",
  },
  {
    lane: "doctor",
    title: "Writes the prescription",
    body: "Dose pattern, food timing and number of days, with a preview of what the patient will hear. The app never suggests a medicine.",
  },
  {
    lane: "patient",
    title: "Hears every medicine and takes home a slip",
    body: "Each medicine is read aloud in their language. The PDF slip is in their language and English, with morning, afternoon and night marked.",
  },
];

export function HowItWorks() {
  const photo = sectionPhotos.kiosk;
  return (
    <Section id="how" tone="paper">
      <Container className="grid gap-12 lg:grid-cols-[0.9fr_1.1fr] lg:gap-16">
        <div className="self-start lg:sticky lg:top-28">
          <SectionHead title="How a visit works" sub="Seven steps, from the kiosk to a clear prescription in the patient's language." />
          {photo.src && (
            <img
              src={photo.src}
              alt={photo.alt}
              width={960}
              height={640}
              loading="lazy"
              decoding="async"
              className="mt-8 aspect-[3/2] w-full rounded-[20px] border border-line object-cover"
            />
          )}
          <ul
            className={`${photo.src ? "mt-4" : "mt-8"} flex flex-wrap gap-x-6 gap-y-2 rounded-[14px] bg-canvas px-4 py-3 text-[14px] text-ink-muted`}
            aria-label="Legend"
          >
            <li className="flex items-center gap-2">
              <span className="h-3 w-3 rounded-full bg-marigold" aria-hidden="true" /> Patient steps
            </li>
            <li className="flex items-center gap-2">
              <span className="h-3 w-3 rounded-full bg-stamp" aria-hidden="true" /> Doctor steps
            </li>
          </ul>
        </div>

        <ol>
          {STEPS.map((s, i) => {
            const doctor = s.lane === "doctor";
            const last = i === STEPS.length - 1;
            return (
              <li key={s.title} className="relative flex gap-4 pb-8 last:pb-0">
                {!last && <span aria-hidden="true" className="absolute bottom-0 left-[17.5px] top-9 w-px bg-line" />}
                <span
                  className={`relative z-10 flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-[16px] font-bold tabular ${
                    doctor ? "bg-stamp text-white" : "bg-marigold text-ink"
                  }`}
                >
                  {i + 1}
                </span>
                <div className="max-w-[34rem] pt-0.5">
                  <span
                    className={`inline-block rounded-full px-2.5 py-0.5 text-[12px] font-semibold ${
                      doctor ? "bg-stamp-soft text-stamp" : "bg-marigold-soft text-marigold-deep"
                    }`}
                  >
                    {doctor ? "Doctor" : "Patient"}
                  </span>
                  <h3 className="mt-1.5 text-[19px] font-bold leading-snug text-ink">{s.title}</h3>
                  <p className="mt-1.5 text-[16px] leading-relaxed text-ink-muted">{s.body}</p>
                </div>
              </li>
            );
          })}
        </ol>
      </Container>
    </Section>
  );
}
