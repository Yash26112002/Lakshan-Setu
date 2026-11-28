import { useState } from "react";
import { ChevronDown, ChevronRight } from "lucide-react";

interface TranscriptEntry {
  at: string;
  text: string;
  source: string;
}

interface TranscriptPanelProps {
  transcript: TranscriptEntry[];
}

export function TranscriptPanel({ transcript }: TranscriptPanelProps) {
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
                className="flex gap-4 px-4 py-2.5 text-sm border-b border-slate-100 last:border-0 odd:bg-slate-50"
              >
                <span className="text-xs text-ink-muted font-mono whitespace-nowrap pt-0.5 w-12 shrink-0">
                  {t.at}
                </span>
                <span className="font-devanagari text-ink flex-1 leading-relaxed">{t.text}</span>
                <span className="text-xs text-ink-muted whitespace-nowrap pt-0.5 shrink-0">
                  {t.source}
                </span>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
