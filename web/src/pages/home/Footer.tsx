import { Link } from "react-router-dom";
import { ArrowUpRight } from "lucide-react";
import { Logo } from "@/components/brand/Logo";
import { liveLanguageList, site } from "@/content/site";
import { Container } from "./Section";

export function Footer() {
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
          <p className="mt-2 max-w-sm text-[14px] leading-relaxed text-ink-faint">
            Available in {liveLanguageList()}.
          </p>
          <p className="mt-2 max-w-sm text-[14px] leading-relaxed text-ink-faint">
            Scene images are AI-generated illustrations.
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
