import { Link } from "react-router-dom";
import { ArrowUpRight, Ear, Github, Languages as LanguagesIcon, Linkedin, Play, Stethoscope } from "lucide-react";
import { Avatar } from "@/components/Avatar";
import { Logo } from "@/components/brand/Logo";
import { Button } from "@/components/ui/button";
import { site, stories, taglines } from "@/content/site";
import { LANGUAGE_NAMES } from "@/lib/languages";
import { HeroSlip } from "./home/HeroSlip";
import { Languages } from "./home/Languages";

const NAV = [
  { href: "#languages", label: "Languages" },
  { href: "#how", label: "How it works" },
  { href: "#stories", label: "Stories" },
  { href: "#demo", label: "Demo" },
  { href: "#team", label: "Team" },
];

function Container({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <div className={`mx-auto w-full max-w-[1200px] px-5 sm:px-8 ${className}`}>{children}</div>;
}

function SectionHead({ title, sub }: { title: string; sub?: string }) {
  return (
    <div className="max-w-[40rem]">
      <h2 className="font-display text-[34px] leading-[1.15] text-ink sm:text-[44px]">{title}</h2>
      {sub && <p className="mt-3 text-[18px] text-ink-muted">{sub}</p>}
    </div>
  );
}

function Nav() {
  return (
    <header className="sticky top-0 z-40 border-b border-line/80 bg-paper/90 backdrop-blur">
      <Container className="flex h-[72px] items-center justify-between gap-6">
        <Logo />
        <nav aria-label="Sections" className="hidden items-center gap-7 text-[16px] font-medium text-ink-muted lg:flex">
          {NAV.map((n) => (
            <a key={n.href} href={n.href} className="rounded transition-colors hover:text-ink">
              {n.label}
            </a>
          ))}
        </nav>
        <div className="flex items-center gap-2">
          <Button asChild variant="ghost" className="hidden sm:inline-flex">
            <Link to="/doctor/login">Doctor sign in</Link>
          </Button>
          <Button asChild>
            <Link to="/patient">Start as patient</Link>
          </Button>
        </div>
      </Container>
    </header>
  );
}

function Hero() {
  return (
    <section className="bg-paper">
      <Container className="grid items-center gap-14 py-14 lg:grid-cols-[1.02fr_0.98fr] lg:py-24">
        <div>
          <h1 className="font-display text-[42px] leading-[1.06] tracking-[-0.01em] text-ink sm:text-[58px]">
            Speak in your own language. The doctor reads it in English.
          </h1>
          <ul className="mt-5 flex flex-wrap gap-x-7 gap-y-1 font-display text-[22px] text-stamp sm:text-[26px]">
            {taglines.map((t) => (
              <li key={t.lang} lang={t.lang === "pa" ? "pa" : "hi"}>
                {t.text}
              </li>
            ))}
          </ul>
          <p className="mt-6 max-w-[34rem] text-[19px] leading-relaxed text-ink-muted">
            Lakshan Setu is a voice kiosk for clinic waiting rooms. Patients describe their problem in Hindi, Haryanvi or
            Punjabi. The doctor gets one clear English page with the patient's own words beside every symptom, asks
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
          <ul className="mt-10 flex flex-wrap gap-x-7 gap-y-3 text-[15px] text-ink-muted">
            <li className="flex items-center gap-2">
              <LanguagesIcon className="h-4 w-4 shrink-0 text-stamp" aria-hidden="true" />
              Hindi, Haryanvi and Punjabi
            </li>
            <li className="flex items-center gap-2">
              <Ear className="h-4 w-4 shrink-0 text-stamp" aria-hidden="true" />
              Their own words stay beside every symptom
            </li>
            <li className="flex items-center gap-2">
              <Stethoscope className="h-4 w-4 shrink-0 text-stamp" aria-hidden="true" />
              The doctor decides, the app never prescribes
            </li>
          </ul>
        </div>
        <HeroSlip />
      </Container>
    </section>
  );
}

function Stories() {
  const loop = [...stories, ...stories];
  return (
    <section id="stories" className="scroll-mt-20 bg-canvas py-20">
      <Container>
        <SectionHead
          title="A morning in clinics across Haryana, Punjab and the Hindi belt"
          sub="Illustrative cases built from our phrase lists, not real patients. Hover to pause."
        />
      </Container>
      <div className="group mt-10 overflow-hidden [mask-image:linear-gradient(to_right,transparent,black_6%,black_94%,transparent)] motion-reduce:overflow-x-auto">
        <ul className="flex w-max gap-5 px-5 animate-marquee group-hover:[animation-play-state:paused] motion-reduce:animate-none">
          {loop.map((s, i) => (
            <li
              key={`${s.said}-${i}`}
              aria-hidden={i >= stories.length}
              className="flex w-[340px] shrink-0 flex-col overflow-hidden rounded-[22px] border border-line bg-paper sm:w-[380px]"
            >
              {s.photo && (
                <div className="relative w-full overflow-hidden bg-canvas">
                  <img
                    src={s.photo}
                    alt={`${s.place}`}
                    className="aspect-[3/2] w-full object-cover"
                    loading="lazy"
                    draggable={false}
                  />
                </div>
              )}
              <div className="flex flex-1 flex-col p-6">
                <p className="flex flex-wrap items-center gap-2 text-[14px] text-ink-muted">
                  <span className="rounded-full bg-canvas px-2.5 py-0.5 text-[13px] font-semibold text-ink ring-1 ring-line">
                    {LANGUAGE_NAMES[s.language]}
                  </span>
                  <span>{s.place}</span>
                </p>
                <p className="mt-2 text-[14px] font-semibold text-ink-muted">{s.who}</p>
                <p lang={s.language === "pa" ? "pa" : "hi"} className="mt-3 font-display text-[26px] leading-snug text-ink">
                  “<span className="hl">{s.said}</span>”
                </p>
                <p className="mt-3 flex-1 text-[16px] leading-relaxed text-ink-muted">{s.happened}</p>
                <div className="mt-5 border-t border-dashed border-line pt-4">
                  <p className="text-[15px]">
                    <span className="text-ink-muted">Doctor sees </span>
                    <span className="font-semibold text-ink">{s.doctorSaw}</span>
                  </p>
                </div>
              </div>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

const PROBLEMS: Array<{ phrase: string; lang: "hi" | "pa"; language: string; title: string; body: string }> = [
  {
    phrase: "जी उचटना",
    lang: "hi",
    language: "Haryanvi",
    title: "The doctor is new to the village. The phrase is not.",
    body: "Doctors are often transferred to villages where they do not speak the local language. This phrase can mean no appetite, nausea, or low mood. A translator picks one; the app keeps the patient's own words and tells the doctor it can mean more than one thing.",
  },
  {
    phrase: "ਸਿਰ ਭਾਰਾ ਲੱਗਦਾ ਹੈ",
    lang: "pa",
    language: "Punjabi",
    title: "Villagers describe how it feels, not the medical name",
    body: "A doctor trained in another state hears everyday words, not textbook ones. The app keeps the patient's exact words beside a clear English term, so the doctor can judge.",
  },
  {
    phrase: "दवाई कब खानी है?",
    lang: "hi",
    language: "Hindi",
    title: "Medicines leave unexplained",
    body: "The doctor writes in English. The patient hears every medicine read aloud in their own language and gets a slip with morning, afternoon and night marked.",
  },
];

function Problem() {
  return (
    <section className="bg-paper py-20 lg:py-24">
      <Container>
        <SectionHead
          title="When the doctor and the village do not share a language"
          sub="Doctors are often transferred to villages where they do not speak the local language, and a consult is short. Three things slip through most often."
        />
        <div className="mt-12 grid gap-10 md:grid-cols-3 md:gap-0">
          {PROBLEMS.map((p, i) => (
            <article key={p.title} className={`md:px-8 ${i > 0 ? "md:border-l md:border-line" : "md:pl-0"}`}>
              <p lang={p.lang} className="font-display text-[30px] leading-snug text-ink">
                <span className="hl">{p.phrase}</span>
              </p>
              <p className="mt-1 text-[13px] font-semibold text-ink-faint">{p.language}</p>
              <h3 className="mt-4 text-[21px] font-bold text-ink">{p.title}</h3>
              <p className="mt-2 text-[17px] leading-relaxed text-ink-muted">{p.body}</p>
            </article>
          ))}
        </div>
        <div className="mt-14 rounded-[22px] border border-line bg-canvas px-7 py-7 md:px-10">
          <h3 className="text-[22px] font-bold text-ink">Care that reaches the village</h3>
          <p className="mt-2 max-w-3xl text-[17px] leading-relaxed text-ink-muted">
            The patient does not have to be in the same room. From a village health post or a phone, they say what is wrong in
            their own language. The doctor, at a clinic far away, reads a clear English history, asks questions that the
            patient hears in their own language, and sends back a prescription they can hear and download. No long journey just
            to be understood.
          </p>
        </div>
      </Container>
    </section>
  );
}

const STEPS: Array<{ lane: "patient" | "doctor"; title: string; body: string }> = [
  {
    lane: "patient",
    title: "Picks their language and signs in with name and age",
    body: "Hindi, Haryanvi or Punjabi on big buttons, written in their own script. Prompts are read aloud. No app to install, no phone number.",
  },
  {
    lane: "patient",
    title: "Speaks the problem in their own words",
    body: "The words appear on screen in Devanagari or Gurmukhi as they are spoken. The app only listens; it never quizzes the patient.",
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

function HowItWorks() {
  return (
    <section id="how" className="scroll-mt-20 bg-canvas py-20 lg:py-24">
      <Container>
        <SectionHead
          title="One visit, two screens"
          sub="The patient's kiosk and the doctor's dashboard stay in sync while the visit moves back and forth."
        />
        <div className="mt-12 hidden grid-cols-[1fr_56px_1fr] text-[15px] font-semibold text-ink-muted md:grid">
          <p className="text-right">Patient at the kiosk</p>
          <span />
          <p>Doctor at the desk</p>
        </div>
        <ol className="relative mt-4 md:mt-6">
          <span aria-hidden="true" className="absolute bottom-6 left-[19px] top-6 w-px bg-stamp/25 md:left-1/2" />
          {STEPS.map((s, i) => {
            const right = s.lane === "doctor";
            return (
              <li key={s.title} className="relative grid grid-cols-[40px_1fr] gap-4 pb-8 md:grid-cols-[1fr_56px_1fr] md:gap-0">
                <div className={`hidden md:block ${right ? "" : "pr-8 text-right"}`}>
                  {!right && <Step title={s.title} body={s.body} align="right" />}
                </div>
                <span
                  className={`relative z-10 flex h-10 w-10 items-center justify-center justify-self-center rounded-full text-[17px] font-bold tabular ${right ? "bg-stamp text-white" : "bg-marigold text-ink"
                    }`}
                >
                  {i + 1}
                </span>
                <div className={right ? "md:pl-8" : "md:hidden"}>
                  <p className="mb-1 text-[13px] font-semibold text-ink-faint md:hidden">
                    {right ? "Doctor" : "Patient"}
                  </p>
                  <Step title={s.title} body={s.body} align="left" />
                </div>
              </li>
            );
          })}
        </ol>
      </Container>
    </section>
  );
}

function Step({ title, body, align }: { title: string; body: string; align: "left" | "right" }) {
  return (
    <div className={align === "right" ? "ml-auto max-w-[28rem]" : "max-w-[28rem]"}>
      <h3 className="text-[20px] font-bold leading-snug text-ink">{title}</h3>
      <p className="mt-1 text-[16px] leading-relaxed text-ink-muted">{body}</p>
    </div>
  );
}

function Demo() {
  const id = site.demoYoutubeId.trim();
  return (
    <section id="demo" className="scroll-mt-20 bg-paper py-20 lg:py-24">
      <Container className="grid items-center gap-12 lg:grid-cols-[0.85fr_1.15fr]">
        <div>
          <SectionHead
            title="Watch a full visit"
            sub="A Haryanvi patient and a Punjabi patient speak, the doctor asks a question, and the prescription comes back in their language with a PDF. Under three minutes."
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
        <div className="relative aspect-video overflow-hidden rounded-[24px] border border-line bg-ink shadow-lift">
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
    </section>
  );
}

function Principle() {
  return (
    <section className="bg-stamp py-20 text-white lg:py-24">
      <Container>
        <p className="max-w-[46rem] font-display text-[36px] leading-[1.2] sm:text-[48px]">
          The doctor decides. The app listens and explains.
        </p>
        <ul className="mt-4 flex flex-wrap gap-x-8 gap-y-1 font-display text-[22px] text-white/75">
          <li lang="hi">फ़ैसला डॉक्टर का। ऐप सिर्फ़ सुनता और समझाता है।</li>
          <li lang="hi">फैसला डागदर का। सुणना अर समझाणा म्हारा काम।</li>
          <li lang="pa">ਫ਼ੈਸਲਾ ਡਾਕਟਰ ਦਾ। ਸੁਣਨਾ ਤੇ ਸਮਝਾਉਣਾ ਸਾਡਾ।</li>
        </ul>
        <div className="mt-12 grid gap-8 border-t border-white/20 pt-8 text-[17px] leading-relaxed text-white/85 md:grid-cols-3">
          <p>
            <strong className="block text-white">Never diagnoses or suggests medicine.</strong>
            When a patient asks for a tablet, the app says the doctor will decide and tells the doctor they asked.
          </p>
          <p>
            <strong className="block text-white">Every translation can be checked.</strong>
            The patient's own words stay beside each symptom. Phrases not yet checked by a native speaker are marked.
          </p>
          <p>
            <strong className="block text-white">Works in all three languages.</strong>
            Patients can type or speak. With a Sarvam key, voice input, spoken prompts and translation switch on for Hindi, Haryanvi and Punjabi.
          </p>
        </div>
      </Container>
    </section>
  );
}

function Team() {
  return (
    <section id="team" className="scroll-mt-20 bg-paper py-20 lg:py-24">
      <Container>
        <SectionHead title="The team" sub={site.builtFor} />
        <div className="mt-12 grid gap-10 md:grid-cols-2">
          {site.founders.map((f) => (
            <article key={f.name + f.role} className="flex flex-col gap-6 sm:flex-row">
              <Avatar name={f.name} src={f.photo} className="h-36 w-36 shrink-0 rounded-[28px] text-3xl" />
              <div>
                <h3 className="font-display text-[30px] leading-tight text-ink">{f.name}</h3>
                <p className="mt-1 text-[16px] font-semibold text-stamp">{f.role}</p>
                <p className="mt-3 text-[17px] leading-relaxed text-ink-muted">{f.bio}</p>
                <div className="mt-4 flex gap-2">
                  {f.linkedin && (
                    <a
                      href={f.linkedin}
                      target="_blank"
                      rel="noreferrer"
                      aria-label={`${f.name} on LinkedIn`}
                      className="inline-flex h-10 w-10 items-center justify-center rounded-xl border border-line text-ink-muted hover:border-stamp/40 hover:text-stamp"
                    >
                      <Linkedin className="h-4 w-4" />
                    </a>
                  )}
                  {f.github && (
                    <a
                      href={f.github}
                      target="_blank"
                      rel="noreferrer"
                      aria-label={`${f.name} on GitHub`}
                      className="inline-flex h-10 w-10 items-center justify-center rounded-xl border border-line text-ink-muted hover:border-stamp/40 hover:text-stamp"
                    >
                      <Github className="h-4 w-4" />
                    </a>
                  )}
                </div>
              </div>
            </article>
          ))}
        </div>
      </Container>
    </section>
  );
}

function Footer() {
  return (
    <footer className="border-t border-line bg-canvas py-12">
      <Container className="grid gap-10 md:grid-cols-[1.4fr_1fr_1fr]">
        <div>
          <Logo />
          <p className="mt-4 max-w-sm text-[15px] leading-relaxed text-ink-muted">
            A hackathon prototype, not a medical device. In an emergency, call 108.
          </p>
          <p className="mt-2 max-w-sm text-[14px] leading-relaxed text-ink-faint">
            Runs with no API keys. Voice needs a Sarvam key.
          </p>
        </div>
        <nav aria-label="Product" className="flex flex-col gap-2 text-[15px]">
          <p className="font-semibold text-ink">Try it</p>
          <Link className="text-ink-muted hover:text-ink" to="/patient">Patient kiosk</Link>
          <Link className="text-ink-muted hover:text-ink" to="/doctor/login">Doctor sign in</Link>
          <Link className="text-ink-muted hover:text-ink" to="/demo">Split-screen demo</Link>
        </nav>
        <nav aria-label="Project" className="flex flex-col gap-2 text-[15px]">
          <p className="font-semibold text-ink">Project</p>
          <Link className="text-ink-muted hover:text-ink" to="/eval">Lexicon accuracy check</Link>
          {site.repoUrl && (
            <a className="inline-flex items-center gap-1 text-ink-muted hover:text-ink" href={site.repoUrl} target="_blank" rel="noreferrer">
              Source code on GitHub <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
            </a>
          )}
          <a className="text-ink-muted hover:text-ink" href="/docs">API reference</a>
        </nav>
      </Container>
    </footer>
  );
}

export default function Home() {
  return (
    <div className="min-h-screen bg-paper">
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-paper focus:px-4 focus:py-2">
        Skip to content
      </a>
      <Nav />
      <main id="main">
        <Hero />
        <Languages />
        <Stories />
        <Problem />
        <HowItWorks />
        <Demo />
        <Principle />
        <Team />
      </main>
      <Footer />
    </div>
  );
}