import { useState } from "react";
import { ChevronDown, ChevronRight } from "lucide-react";
import type { PatientLang } from "@/lib/types";
import { clockTime } from "@/lib/utils";
import { htmlLangFor } from "@/i18n";

interface TranscriptEntry {
  /** UTC timestamp (ISO 8601). */
  at: string;
  text: string;
  source: string;
  english_gist?: string | null;
}

interface TranscriptPanelProps {
  transcript: TranscriptEntry[];
  language?: PatientLang;
}

export function TranscriptPanel({ transcript, language }: TranscriptPanelProps) {
  const [open, setOpen] = useState(false);

  return (
    <div>
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex items-center gap-1.5 text-sm text-ink-muted hover:text-ink transition-colors"
      >
        {open ? (
          <ChevronDown className="w-4 h-4" />
        ) : (
          <ChevronRight className="w-4 h-4" />
        )}
        Full transcript ({transcript.length} line{transcript.length !== 1 ? "s" : ""})
      </button>

      {open && (
        <div className="mt-3 border border-slate-200 rounded-xl overflow-hidden">
          {transcript.length === 0 ? (
            <p className="px-4 py-3 text-sm text-ink-muted">No transcript recorded.</p>
          ) : (
            transcript.map((t, i) => (
              <div
                key={i}
                className="border-b border-slate-100 last:border-0 odd:bg-slate-50"
              >
                <div className="flex gap-4 px-4 py-2.5 text-sm">
                  <span className="text-xs text-ink-muted font-mono whitespace-nowrap pt-0.5 w-12 shrink-0">
                    {clockTime(t.at)}
                  </span>
                  <div className="flex-1 min-w-0">
                    <div lang={htmlLangFor(language ?? "hi")} className="font-devanagari text-ink leading-relaxed">
                      {t.text}
                    </div>
                    {t.english_gist && (
                      <div className="mt-1 text-xs text-ink-muted">
                        <span className="italic">{t.english_gist}</span>
                        <span className="ml-2 not-italic text-[11px] uppercase tracking-wide opacity-70">
                          Machine translation, may be wrong
                        </span>
                      </div>
                    )}
                  </div>
                  <span className="text-xs text-ink-muted whitespace-nowrap pt-0.5 shrink-0">
                    {t.source}
                  </span>
                </div>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
