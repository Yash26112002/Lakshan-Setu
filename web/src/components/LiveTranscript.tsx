import type { MatchResult } from "@/lib/types";

export interface TranscriptLine {
  text: string;
  matches: MatchResult[];
}

function HighlightedLine({ line }: { line: TranscriptLine }) {
  const { text, matches } = line;
  if (!matches.length) return <>{text}</>;
  const sorted = [...matches].sort((a, b) => a.span[0] - b.span[0]);
  const parts: JSX.Element[] = [];
  let cursor = 0;
  sorted.forEach((m, idx) => {
    const [s, e] = m.span;
    if (s < cursor) return;
    if (s > cursor) parts.push(<span key={`t-${idx}`}>{text.slice(cursor, s)}</span>);
    parts.push(
      <span key={`m-${idx}`} className="hl hl-sweep">
        {text.slice(s, e)}
      </span>
    );
    cursor = e;
  });
  if (cursor < text.length) parts.push(<span key="tail">{text.slice(cursor)}</span>);
  return <>{parts}</>;
}

export function LiveTranscript({
  lines,
  interimText,
  processing,
  placeholder = "माइक दबाइए और बोलिए। आप जो बोलेंगे, यहाँ लिखा दिखेगा।",
}: {
  lines: TranscriptLine[];
  interimText: string;
  processing?: boolean;
  placeholder?: string;
}) {
  return (
    <div
      aria-live="polite"
      lang="hi"
      className="ruled flex min-h-[176px] w-full flex-col gap-3 rounded-[24px] border border-line bg-paper px-7 py-6 text-[30px] leading-[1.5] text-ink"
    >
      {lines.map((line, i) => (
        <p key={i}>
          <HighlightedLine line={line} />
        </p>
      ))}
      {interimText && <p className="text-ink-faint">{interimText}</p>}
      {lines.length === 0 && !interimText && <p className="text-[22px] text-ink-faint">{placeholder}</p>}
      {processing && <span className="text-[16px] text-ink-muted">समझ रहे हैं…</span>}
    </div>
  );
}
