import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";
import { cn } from "@/lib/utils";
import { en } from "./en";
import type { Strings } from "./hi";

const KEY = "ls-english-help";

function readSetting(): boolean {
  try {
    return window.localStorage.getItem(KEY) !== "off"; // default: on
  } catch {
    return true;
  }
}

interface EnglishHelp {
  on: boolean;
  toggle: () => void;
}

const EnglishHelpContext = createContext<EnglishHelp>({ on: true, toggle: () => {} });

/** Wraps the kiosk. The setting is kept in localStorage and defaults to on. */
export function EnglishHelpProvider({ children }: { children: ReactNode }) {
  const [on, setOn] = useState<boolean>(readSetting);
  const toggle = useCallback(() => {
    setOn((prev) => {
      const next = !prev;
      try {
        window.localStorage.setItem(KEY, next ? "on" : "off");
      } catch {
        /* private mode: the setting just lasts for this page */
      }
      return next;
    });
  }, []);
  const value = useMemo(() => ({ on, toggle }), [on, toggle]);
  return <EnglishHelpContext.Provider value={value}>{children}</EnglishHelpContext.Provider>;
}

export function useEnglishHelp(): EnglishHelp {
  return useContext(EnglishHelpContext);
}

/** The English strings, for the help lines. */
export function useEn(): Strings {
  return en;
}

/** A small English line under the patient's language. Renders nothing when help is off.
 *  `force`: show it whatever the toggle says (the language screen, before any language is chosen). */
export function En({
  children,
  size = "md",
  onDark = false,
  force = false,
  className,
}: {
  children: ReactNode;
  size?: "md" | "sm";
  onDark?: boolean;
  force?: boolean;
  className?: string;
}) {
  const { on } = useEnglishHelp();
  if (!on && !force) return null;
  return (
    <span
      lang="en"
      className={cn(
        "mt-1 block font-normal leading-snug",
        size === "sm" ? "text-[13px]" : "text-[15px]",
        onDark ? "text-white/80" : "text-ink-faint",
        className
      )}
    >
      {children}
    </span>
  );
}
