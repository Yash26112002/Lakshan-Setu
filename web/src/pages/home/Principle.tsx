import { Eye, Languages, ShieldCheck } from "lucide-react";
import { liveLanguages } from "@/content/site";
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
    body: "The patient's own words stay beside each symptom. Phrases not yet checked by a native speaker are marked.",
  },
  {
    Icon: Languages,
    title: "Made to grow with new languages.",
    body: "Patients can type or speak. With a Sarvam key, voice input, spoken prompts and translation switch on for every supported language.",
  },
];

export function Principle() {
  return (
    <Section tone="stamp">
      <Container>
        <SectionHead onDark title="The doctor decides. The app listens and explains." />
        <ul className="mt-10 grid gap-x-10 gap-y-5 sm:grid-cols-2 lg:grid-cols-3">
          {liveLanguages.map((l) => (
            <li key={l.code}>
              <p className="text-[13px] text-white/60">{l.name}</p>
              <p lang={l.htmlLang} className="mt-0.5 font-display text-[22px] leading-snug text-white/90">
                {l.principleLine}
              </p>
            </li>
          ))}
        </ul>
        <div className="mt-10 grid gap-5 md:grid-cols-3">
          {POINTS.map(({ Icon, title, body }) => (
            <div key={title} className="rounded-2xl border border-white/15 bg-white/5 p-6">
              <Icon className="h-6 w-6 text-marigold" aria-hidden="true" />
              <p className="mt-3 text-[17px] font-bold text-white">{title}</p>
              <p className="mt-1.5 text-[16px] leading-relaxed text-white/85">{body}</p>
            </div>
          ))}
        </div>
      </Container>
    </Section>
  );
}
