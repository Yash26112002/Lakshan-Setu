import type { PatientLang } from "@/lib/types";

interface PatientQuoteProps {
  children: React.ReactNode;
  className?: string;
  /** The patient's language, so Punjabi gets a Gurmukhi font. */
  language?: PatientLang;
}

/** The patient's own words, marked with the marigold highlighter. */
export function PatientQuote({ children, className = "", language }: PatientQuoteProps) {
  return (
    <span lang={language === "pa" ? "pa" : "hi"} className={`hl font-devanagari text-ink leading-relaxed ${className}`}>
      {children}
    </span>
  );
}
