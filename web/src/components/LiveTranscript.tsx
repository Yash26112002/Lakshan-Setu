import { En, useEn, useLanguage, useT } from "@/i18n";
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
}: {
  lines: TranscriptLine[];
  interimText: string;
  processing?: boolean;
}) {
  const t = useT();
  const en = useEn();
  const { htmlLang } = useLanguage();
  return (
    <div
      aria-live="polite"
      lang={htmlLang}
      className="ruled flex min-h-[176px] w-full flex-col gap-3 rounded-[24px] border border-line bg-paper px-7 py-6 text-[30px] leading-[1.5] text-ink"
    >
      {lines.map((line, i) => (
        <p key={i}>
          <HighlightedLine line={line} />
        </p>
      ))}
      {interimText && (
        <p className="text-ink-faint">
          {interimText}
          <En size="sm">{en.record.understanding}</En>
        </p>
      )}
      {lines.length === 0 && !interimText && <p className="text-[22px] text-ink-faint">{t.record.transcriptPlaceholder}</p>}
      {processing && (
        <span className="text-[16px] text-ink-muted">
          {t.record.understanding}
          <En size="sm">{en.record.understanding}</En>
        </span>
      )}
    </div>
  );
}
