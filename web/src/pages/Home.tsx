import { Link } from "react-router-dom";
import { ArrowUpRight, Github, KeyRound, Linkedin, MonitorSmartphone, Play, ShieldCheck } from "lucide-react";
import { Avatar } from "@/components/Avatar";
import { Logo } from "@/components/brand/Logo";
import { Button } from "@/components/ui/button";
import { site, stories } from "@/content/site";
import { HeroSlip } from "./home/HeroSlip";

const NAV = [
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
            Patients speak in their own words. Doctors read a clear history.
          </h1>
          <p lang="hi" className="mt-5 font-display text-[24px] text-stamp sm:text-[28px]">
            आपकी बोली, डॉक्टर की समझ।
          </p>
          <p className="mt-6 max-w-[34rem] text-[19px] leading-relaxed text-ink-muted">
            A voice kiosk for OPDs. Patients describe symptoms in Hindi or Haryanvi; the doctor gets a one-screen
            English history with their exact words, asks follow-ups the patient hears in Hindi, and sends back medicines
            the patient can listen to and download.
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
              <KeyRound className="h-4 w-4 shrink-0 text-stamp" aria-hidden="true" />
              Runs with no API keys
            </li>
            <li className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 shrink-0 text-stamp" aria-hidden="true" />
              Never diagnoses or prescribes
            </li>
            <li className="flex items-center gap-2">
              <MonitorSmartphone className="h-4 w-4 shrink-0 text-stamp" aria-hidden="true" />
              Works in Chrome and Edge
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
          title="A morning at the community health centre"
          sub="Illustrative cases built from our phrase list, not real patients. Hover to pause."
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
                    alt={s.who}
                    className="w-full object-contain"
                    loading="lazy"
                    draggable={false}
                  />
                  {s.urgent && (
                    <span className="absolute right-3 top-3 -rotate-3 rounded-md border-2 border-alert bg-paper px-1.5 text-[11px] font-bold text-alert">
                      See first
                    </span>
                  )}
                </div>
              )}
              <div className="flex flex-1 flex-col p-6">
              <p className="text-[14px] font-semibold text-ink-muted">{s.who}</p>
              <p lang="hi" className="mt-3 font-display text-[26px] leading-snug text-ink">
                "<span className="hl">{s.said}</span>"
              </p>
              <p className="mt-3 flex-1 text-[16px] leading-relaxed text-ink-muted">{s.happened}</p>
              <div className="mt-5 flex items-center justify-between gap-3 border-t border-dashed border-line pt-4">
                <p className="text-[15px]">
                  <span className="text-ink-muted">Doctor sees </span>
                  <span className={`font-semibold ${s.urgent ? "text-alert" : "text-ink"}`}>{s.doctorSaw}</span>
                </p>
                {s.urgent && !s.photo && (
                  <span className="-rotate-3 shrink-0 rounded-md border-2 border-alert px-1.5 text-[12px] font-bold text-alert">
                    See first
                  </span>
                )}
              </div>
              </div>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

const PROBLEMS = [
  {
    phrase: "जी उचटना",
    title: "One phrase, three meanings",
    body: "It can mean no appetite, nausea, or low mood. A translator picks one; the app asks the patient once, in their own words, and records the answer.",
  },
  {
    phrase: "सीने में गैस का दर्द",
    title: "Danger hidden in everyday words",
    body: "It sounds like acidity. With sweating or breathlessness it is a cardiac red flag, so the patient goes to the top of the queue on both screens.",
  },
  {
    phrase: "दवाई कब खानी है?",
    title: "Medicines leave the room unexplained",
    body: "The doctor writes in English. The patient hears every medicine in Hindi and takes home a slip with morning, afternoon and night marked.",
  },
];

function Problem() {
  return (
    <section className="bg-paper py-20 lg:py-24">
      <Container>
        <SectionHead
          title="What gets lost in a two-minute consult"
          sub="Busy OPDs run on short conversations across a language gap. Three things slip through most often."
        />
        <div className="mt-12 grid gap-10 md:grid-cols-3 md:gap-0">
          {PROBLEMS.map((p, i) => (
            <article key={p.title} className={`md:px-8 ${i > 0 ? "md:border-l md:border-line" : "md:pl-0"}`}>
              <p lang="hi" className="font-display text-[30px] leading-snug text-ink">
                <span className="hl">{p.phrase}</span>
              </p>
              <h3 className="mt-4 text-[21px] font-bold text-ink">{p.title}</h3>
              <p className="mt-2 text-[17px] leading-relaxed text-ink-muted">{p.body}</p>
            </article>
          ))}
        </div>
      </Container>
    </section>
  );
}

const STEPS: Array<{ lane: "patient" | "doctor"; title: string; body: string }> = [
  { lane: "patient", title: "Signs in with name and age", body: "Big buttons and Hindi prompts read aloud. No app, no phone number." },
  {
    lane: "patient",
    title: "Speaks the problem in their own words",
    body: "A live Devanagari transcript. If a phrase can mean more than one thing, the app asks once.",
  },
  {
    lane: "doctor",
    title: "Reads a one-screen English history",
    body: "Each symptom sits next to the patient's exact words. Red flags jump the queue.",
  },
  {
    lane: "doctor",
    title: "Asks a follow-up in one tap",
    body: "Ready-made questions in English and Hindi, or one typed or spoken in Hindi. The patient's screen shows it and reads it aloud.",
  },
  {
    lane: "patient",
    title: "Answers by voice or by tapping",
    body: "Yes, no and choices are one tap. Spoken answers are checked again for danger signs.",
  },
  {
    lane: "doctor",
    title: "Writes the prescription",
    body: "Dose pattern like 1-0-1, food timing and days, with a Hindi preview of what the patient will hear.",
  },
  {
    lane: "patient",
    title: "Hears every medicine and downloads the slip",
    body: "A bilingual PDF with morning, afternoon and night marked, to show the chemist and family.",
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
                  className={`relative z-10 flex h-10 w-10 items-center justify-center justify-self-center rounded-full text-[17px] font-bold tabular ${
                    right ? "bg-stamp text-white" : "bg-marigold text-ink"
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
            sub="A patient speaks in Haryanvi, the doctor asks a question, and the prescription comes back in Hindi with a PDF. Under three minutes."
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
        <p lang="hi" className="mt-4 font-display text-[22px] text-white/75">
          फ़ैसला डॉक्टर का। ऐप सिर्फ़ सुनता और समझाता है।
        </p>
        <div className="mt-12 grid gap-8 border-t border-white/20 pt-8 text-[17px] leading-relaxed text-white/85 md:grid-cols-3">
          <p>
            <strong className="block text-white">Never diagnoses or suggests medicine.</strong>
            When a patient asks for a tablet, the app says the doctor will decide and tells the doctor they asked.
          </p>
          <p>
            <strong className="block text-white">Every translation can be checked.</strong>
            The patient's own words stay beside each symptom, and phrases not yet confirmed by a local speaker are marked.
          </p>
          <p>
            <strong className="block text-white">Starts free.</strong>
            Speech runs in Chrome with no keys. A Sarvam key switches on Indian-language voices and free-text translation.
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
