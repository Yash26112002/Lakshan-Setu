import { Link } from "react-router-dom";
import { Logo } from "@/components/brand/Logo";
import { Button } from "@/components/ui/button";
import { Container } from "./Section";

const NAV = [
  { href: "#how", label: "How it works" },
  { href: "#languages", label: "Languages" },
  { href: "#stories", label: "Stories" },
  { href: "#demo", label: "Demo" },
  { href: "#team", label: "Team" },
];

export function Nav() {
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
