import { useState } from "react";
import { Link } from "react-router-dom";
import * as Dialog from "@radix-ui/react-dialog";
import { Menu, X } from "lucide-react";
import { Logo } from "@/components/brand/Logo";
import { Button } from "@/components/ui/button";
import { Container } from "./Section";

const NAV = [
  { href: "#how", label: "How it works" },
  { href: "#languages", label: "Languages" },
  { href: "#stories", label: "Stories" },
  { href: "#faq", label: "FAQ" },
];

export function Nav() {
  const [open, setOpen] = useState(false);

  /** The sheet locks scrolling while open, so close it first and scroll once it is gone. */
  const goTo = (href: string) => (e: React.MouseEvent) => {
    e.preventDefault();
    setOpen(false);
    window.setTimeout(() => {
      document.querySelector(href)?.scrollIntoView();
      window.history.replaceState(null, "", href);
    }, 60);
  };

  return (
    <header className="sticky top-0 z-40 border-b border-line bg-paper/90 backdrop-blur">
      <Container className="flex h-[72px] items-center justify-between gap-6">
        <Logo compact />
        <nav aria-label="Sections" className="hidden items-center gap-8 text-[16px] font-medium text-ink-muted lg:flex">
          {NAV.map((n) => (
            <a key={n.href} href={n.href} className="rounded transition-colors hover:text-ink">
              {n.label}
            </a>
          ))}
        </nav>
        <div className="flex items-center gap-2">
          <Button asChild variant="ghost" className="hidden lg:inline-flex">
            <Link to="/doctor/login">Doctor sign in</Link>
          </Button>
          <Button asChild>
            <Link to="/patient">Start as patient</Link>
          </Button>
          <Dialog.Root open={open} onOpenChange={setOpen}>
            <Dialog.Trigger asChild>
              <Button variant="outline" size="icon" aria-label="Open menu" className="lg:hidden">
                <Menu className="h-5 w-5" strokeWidth={1.75} aria-hidden="true" />
              </Button>
            </Dialog.Trigger>
            <Dialog.Portal>
              <Dialog.Overlay className="fixed inset-0 z-50 bg-ink/40" />
              <Dialog.Content className="fixed right-0 top-0 z-50 flex h-full w-[min(20rem,88vw)] flex-col bg-paper p-6 shadow-lift">
                <div className="flex items-center justify-between">
                  <Dialog.Title className="text-[17px] font-bold text-ink">Menu</Dialog.Title>
                  <Dialog.Close asChild>
                    <Button variant="ghost" size="icon" aria-label="Close menu">
                      <X className="h-5 w-5" strokeWidth={1.75} aria-hidden="true" />
                    </Button>
                  </Dialog.Close>
                </div>
                <Dialog.Description className="sr-only">Sections of this page and the sign-in links.</Dialog.Description>
                <nav aria-label="Sections" className="mt-6 flex flex-col">
                  {NAV.map((n) => (
                    <a
                      key={n.href}
                      href={n.href}
                      onClick={goTo(n.href)}
                      className="border-b border-line py-4 text-[18px] font-semibold text-ink"
                    >
                      {n.label}
                    </a>
                  ))}
                </nav>
                <div className="mt-8 flex flex-col gap-3">
                  <Button asChild variant="outline" size="lg" onClick={() => setOpen(false)}>
                    <Link to="/doctor/login">Doctor sign in</Link>
                  </Button>
                  <Button asChild size="lg" onClick={() => setOpen(false)}>
                    <Link to="/patient">Start as patient</Link>
                  </Button>
                </div>
              </Dialog.Content>
            </Dialog.Portal>
          </Dialog.Root>
        </div>
      </Container>
    </header>
  );
}
