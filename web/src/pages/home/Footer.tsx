import { Link } from "react-router-dom";
import { ArrowUpRight } from "lucide-react";
import { Logo } from "@/components/brand/Logo";
import { liveLanguageList, site } from "@/content/site";
import { useDemoEnabled } from "@/lib/useDoctor";
import { Container } from "./Section";

/** "लक्षण सेतु means ...": the native name gets its own lang attribute. */
function Meaning({ text }: { text: string }) {
  const at = text.indexOf(" means ");
  if (at < 0) return <>{text}</>;
  return (
    <>
      <span lang="hi">{text.slice(0, at)}</span>
      {text.slice(at)}
    </>
  );
}

export function Footer() {
  const demoOn = useDemoEnabled() === true;
  return (
    <footer className="border-t border-line bg-canvas pb-8 pt-14">
      <Container>
        <div className="grid gap-10 md:grid-cols-[1.4fr_1fr_1fr]">
          <div>
            <Logo />
            <p className="mt-4 max-w-sm text-[15px] leading-relaxed text-ink-muted">
              <Meaning text={site.meaning} />
            </p>
            <p className="mt-2 max-w-sm text-[15px] leading-relaxed text-ink-muted">
              Helps with history-taking and explaining prescriptions. It does not diagnose or prescribe. In an emergency, call
              108.
            </p>
          </div>
          <nav aria-label="Product" className="flex flex-col gap-2 text-[15px]">
            <p className="font-semibold text-ink">Product</p>
            <Link className="text-ink-muted hover:text-ink" to="/patient">Patient kiosk</Link>
            <Link className="text-ink-muted hover:text-ink" to="/doctor/login">Doctor sign in</Link>
            {demoOn && <Link className="text-ink-muted hover:text-ink" to="/demo">Live demo</Link>}
          </nav>
          <nav aria-label="Resources" className="flex flex-col gap-2 text-[15px]">
            <p className="font-semibold text-ink">Resources</p>
            <Link className="text-ink-muted hover:text-ink" to="/eval">Accuracy report</Link>
            {site.repoUrl && (
              <a className="inline-flex items-center gap-1 text-ink-muted hover:text-ink" href={site.repoUrl} target="_blank" rel="noreferrer">
                Source code <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
              </a>
            )}
          </nav>
        </div>
        <div className="mt-10 flex flex-wrap items-center justify-between gap-x-8 gap-y-2 border-t border-line pt-6 text-[14px] text-ink-faint">
          <p>© 2026 Lakshan Setu</p>
          <p>Available in {liveLanguageList()}. More regional languages are coming.</p>
          <p>Images on this page are AI-generated.</p>
        </div>
      </Container>
    </footer>
  );
}
