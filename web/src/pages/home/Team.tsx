import { Github, Linkedin } from "lucide-react";
import { Avatar } from "@/components/Avatar";
import { site } from "@/content/site";
import { Container, Section, SectionHead } from "./Section";

const linkClass =
  "inline-flex h-10 w-10 items-center justify-center rounded-xl border border-line text-ink-muted hover:border-stamp/40 hover:text-stamp";

/** A bio that is empty, or still the template text, is never shown. */
const realBio = (bio: string) => (bio.trim() && !bio.trim().startsWith("Replace") ? bio.trim() : "");

export function Team() {
  return (
    <Section id="team" tone="canvas">
      <Container>
        <SectionHead title="The people building it" sub={site.teamLine.trim() || undefined} />
        <div className="mt-12 grid gap-6 md:grid-cols-2">
          {site.founders.map((f) => {
            const bio = realBio(f.bio);
            return (
              <article
                key={f.name + f.role}
                className="flex h-full flex-col gap-5 rounded-[20px] border border-line bg-paper p-6 shadow-slip sm:flex-row"
              >
                <Avatar name={f.name} src={f.photo} className="h-24 w-24 shrink-0 rounded-[14px] text-2xl md:h-28 md:w-28" />
                <div className="flex flex-1 flex-col">
                  <h3 className="font-display text-[28px] leading-tight text-ink">{f.name}</h3>
                  <p className="mt-1 text-[16px] font-semibold text-stamp">{f.role}</p>
                  {bio && <p className="mt-3 max-w-[34rem] text-[16px] leading-relaxed text-ink-muted">{bio}</p>}
                  {(f.linkedin || f.github) && (
                    <div className="mt-auto flex gap-2 pt-4">
                      {f.linkedin && (
                        <a href={f.linkedin} target="_blank" rel="noreferrer" aria-label={`${f.name} on LinkedIn`} className={linkClass}>
                          <Linkedin className="h-4 w-4" />
                        </a>
                      )}
                      {f.github && (
                        <a href={f.github} target="_blank" rel="noreferrer" aria-label={`${f.name} on GitHub`} className={linkClass}>
                          <Github className="h-4 w-4" />
                        </a>
                      )}
                    </div>
                  )}
                </div>
              </article>
            );
          })}
        </div>
      </Container>
    </Section>
  );
}
