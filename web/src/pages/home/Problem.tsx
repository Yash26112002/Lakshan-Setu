import { BookOpenText, Hand, MessagesSquare, Pill, Smartphone, Volume2 } from "lucide-react";
import { htmlLangOf, languageName, problems, sectionPhotos } from "@/content/site";
import { Container, Section, SectionHead } from "./Section";

const ICONS = { phrase: MessagesSquare, words: BookOpenText, medicine: Pill } as const;

const FEATURES = [
  { Icon: Volume2, text: "Every prompt is read aloud" },
  { Icon: Hand, text: "Buttons in the patient's own script" },
  { Icon: Smartphone, text: "No app to install, no phone number" },
];

export function Problem() {
  const photo = sectionPhotos.reach;
  return (
    <Section id="problem" tone="canvas">
      <Container>
        <SectionHead
          title="What gets lost in a two-minute consult"
          sub="When a patient describes a problem in a local phrase and the doctor writes in English, important detail can slip away."
        />
        <div className="mt-12 grid gap-6 md:grid-cols-3">
          {problems.map((p) => {
            const Icon = ICONS[p.icon];
            return (
              <article key={p.title} className="flex h-full flex-col rounded-[20px] border border-line bg-paper p-6 shadow-slip lg:p-7">
                <div className="flex items-center justify-between">
                  <span className="rounded-full bg-stamp-soft px-2.5 py-0.5 text-[13px] font-semibold text-stamp">
                    {languageName(p.language)}
                  </span>
                  <Icon className="h-5 w-5 text-ink-faint" strokeWidth={1.75} aria-hidden="true" />
                </div>
                <p lang={htmlLangOf(p.language)} className="mt-4 font-display text-[26px] leading-snug text-ink">
                  “<span className="hl">{p.said}</span>”
                </p>
                <h3 className="mt-5 text-[20px] font-bold leading-snug text-ink">{p.title}</h3>
                <p className="mt-2 text-[16px] leading-relaxed text-ink-muted">{p.body}</p>
              </article>
            );
          })}
        </div>

        {/* Care that reaches the village: text left, photo right. With no photo the text spans the card. */}
        <div
          className={
            photo.src
              ? "mt-6 grid overflow-hidden rounded-[20px] border border-line bg-paper shadow-slip lg:grid-cols-2"
              : "mt-6 overflow-hidden rounded-[20px] border border-l-4 border-line border-l-marigold bg-paper shadow-slip"
          }
        >
          <div className="flex flex-col justify-center p-8 lg:p-12">
            <h3 className="font-display text-[30px] leading-tight text-ink">Care that reaches the village</h3>
            <p className="mt-4 max-w-[36rem] text-[17px] leading-relaxed text-ink-muted">
              Built for busy primary health centres and village clinics. Patients can use the kiosk on their own, or with help
              from an ASHA worker or clinic staff. It runs in a modern browser, on a clinic tablet or a phone.
            </p>
            <ul className="mt-6 flex flex-col gap-3">
              {FEATURES.map(({ Icon, text }) => (
                <li key={text} className="flex items-center gap-3 text-[15px] text-ink-muted">
                  <Icon className="h-[18px] w-[18px] shrink-0 text-stamp" strokeWidth={1.75} aria-hidden="true" />
                  {text}
                </li>
              ))}
            </ul>
          </div>
          {photo.src && (
            <div className="relative aspect-[3/2] min-h-[280px] lg:aspect-auto">
              <img
                src={photo.src}
                alt={photo.alt}
                width={960}
                height={640}
                loading="lazy"
                decoding="async"
                className="absolute inset-0 h-full w-full object-cover"
              />
            </div>
          )}
        </div>
      </Container>
    </Section>
  );
}
