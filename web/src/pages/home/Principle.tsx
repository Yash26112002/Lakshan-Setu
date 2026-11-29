import { Eye, Languages, ShieldCheck } from "lucide-react";
import { Container, Section, SectionHead } from "./Section";

const POINTS = [
  {
    Icon: ShieldCheck,
    title: "Never diagnoses or suggests medicine.",
    body: "When a patient asks for a tablet, the app says the doctor will decide and tells the doctor they asked.",
  },
  {
    Icon: Eye,
    title: "Every translation can be checked.",
    body: "The patient's own words stay beside each symptom, and phrases not yet reviewed by a native speaker are marked.",
  },
  {
    Icon: Languages,
    title: "Made to grow with new languages.",
    body: "Each new language brings its own phrase list and voice. The doctor's screen stays the same clear English page.",
  },
];

/** The one dark band on the page. */
export function Principle() {
  return (
    <Section tone="setu">
      <Container>
        <SectionHead onDark title="The doctor decides. The app listens and explains." />
        <div className="mt-12 grid gap-6 md:grid-cols-3">
          {POINTS.map(({ Icon, title, body }) => (
            <div key={title} className="rounded-[20px] border border-white/15 bg-white/[0.06] p-6">
              <Icon className="h-5 w-5 text-marigold" strokeWidth={1.75} aria-hidden="true" />
              <h3 className="mt-4 text-[18px] font-bold leading-snug text-white">{title}</h3>
              <p className="mt-2 text-[16px] leading-relaxed text-white/80">{body}</p>
            </div>
          ))}
        </div>
      </Container>
    </Section>
  );
}
