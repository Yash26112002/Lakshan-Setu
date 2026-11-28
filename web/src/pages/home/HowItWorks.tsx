import { sectionPhotos } from "@/content/site";
import { Container, Section, SectionHead } from "./Section";

const STEPS: Array<{ lane: "patient" | "doctor"; title: string; body: string }> = [
  {
    lane: "patient",
    title: "Picks their language and signs in with name and age",
    body: "Big buttons in their own script, and every prompt is read aloud. No app to install, no phone number.",
  },
  {
    lane: "patient",
    title: "Speaks the problem in their own words",
    body: "The words appear on screen in their own script as they are spoken. The app only listens; it never quizzes the patient.",
  },
  {
    lane: "doctor",
    title: "Reads a one-screen English history",
    body: "Each symptom sits next to the patient's exact words. Patients are listed in the order they arrived.",
  },
  {
    lane: "doctor",
    title: "Asks a question in one tap",
    body: "Pick a ready-made question, or type or speak one in English. The patient sees it in their language and hears it read aloud.",
  },
  {
    lane: "patient",
    title: "Answers by voice",
    body: "A short spoken answer in their own language, kept in their words and shown to the doctor in English.",
  },
  {
    lane: "doctor",
    title: "Writes the prescription",
    body: "Dose pattern like 1-0-1, food timing and days, with a preview in the patient's language of what they will hear.",
  },
  {
    lane: "patient",
    title: "Hears every medicine and downloads the slip",
    body: "A one-page PDF in their language and English, with morning, afternoon and night marked, to show the chemist and family.",
  },
];

export function HowItWorks() {
  const photo = sectionPhotos.kiosk;
  return (
    <Section id="how" tone="paper">
      <Container className="grid gap-12 lg:grid-cols-[0.9fr_1.1fr] lg:gap-14">
        <div className="self-start lg:sticky lg:top-28">
          <SectionHead
            title="One visit, two screens"
            sub="The patient's kiosk and the doctor's dashboard stay in sync while the visit moves back and forth."
          />
          {photo.src && (
            <img
              src={photo.src}
              alt={photo.alt}
              width={960}
              height={640}
              loading="lazy"
              decoding="async"
              className="mt-10 aspect-[3/2] w-full rounded-[22px] border border-line object-cover"
            />
          )}
          <ul className={`${photo.src ? "mt-5" : "mt-8"} flex flex-wrap gap-x-6 gap-y-2 text-[14px] text-ink-muted`} aria-label="Legend">
            <li className="flex items-center gap-2">
              <span className="h-3 w-3 rounded-full bg-marigold" aria-hidden="true" /> Patient at the kiosk
            </li>
            <li className="flex items-center gap-2">
              <span className="h-3 w-3 rounded-full bg-stamp" aria-hidden="true" /> Doctor at the desk
            </li>
          </ul>
        </div>

        <ol>
          {STEPS.map((s, i) => {
            const doctor = s.lane === "doctor";
            const last = i === STEPS.length - 1;
            return (
              <li key={s.title} className="relative flex gap-4 pb-8 last:pb-0">
                {!last && <span aria-hidden="true" className="absolute bottom-0 left-[19px] top-10 w-px bg-stamp/25" />}
                <span
                  className={`relative z-10 flex h-10 w-10 shrink-0 items-center justify-center rounded-full text-[17px] font-bold tabular ${
                    doctor ? "bg-stamp text-white" : "bg-marigold text-ink"
                  }`}
                >
                  {i + 1}
                </span>
                <div className="max-w-[34rem] pt-1">
                  <h3 className="flex flex-wrap items-center gap-x-2.5 gap-y-1 text-[20px] font-bold leading-snug text-ink">
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-[12px] font-semibold ${
                        doctor ? "bg-stamp-soft text-stamp" : "bg-marigold-soft text-marigold-deep"
                      }`}
                    >
                      {doctor ? "Doctor" : "Patient"}
                    </span>
                    {s.title}
                  </h3>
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
