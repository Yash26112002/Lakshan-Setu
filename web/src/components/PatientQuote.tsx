interface PatientQuoteProps {
  children: React.ReactNode;
  className?: string;
}

/** The patient's own words, marked with the marigold highlighter. */
export function PatientQuote({ children, className = "" }: PatientQuoteProps) {
  return <span className={`hl font-devanagari text-ink leading-relaxed ${className}`}>{children}</span>;
}
