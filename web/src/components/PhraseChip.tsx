import { motion, useReducedMotion } from "framer-motion";
import type { MatchResult } from "@/lib/types";

interface PhraseChipProps {
  match: MatchResult;
}

export function PhraseChip({ match }: PhraseChipProps) {
  const prefersReducedMotion = useReducedMotion();

  return (
    <motion.span
      initial={prefersReducedMotion ? false : { opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-teal-50 border border-quote text-sm text-ink"
    >
      <span className="font-devanagari font-medium">{match.patient_words}</span>
      <span aria-hidden="true" className="text-ink-muted">→</span>
      <span className="font-medium text-primary">{match.label_en}</span>
      {!match.verified && (
        <span className="text-[11px] px-1.5 py-0.5 rounded bg-followup-bg text-followup border border-amber-200">
          unverified
        </span>
      )}
    </motion.span>
  );
}
