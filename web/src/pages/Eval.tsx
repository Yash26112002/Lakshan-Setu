import { useQuery } from "@tanstack/react-query";
import { Check, FlaskConical, Terminal, X } from "lucide-react";
import { ModeBadge } from "@/components/ModeBadge";
import { api } from "@/lib/api";
import { LANGUAGE_NAMES } from "@/lib/languages";
import type { EvalLanguage, EvalLanguageResult, EvalResult, EvalRow, EvalScore } from "@/lib/types";
import { htmlLangFor } from "@/i18n";

export default function Eval() {
  const { data, isLoading, isError, error } = useQuery<EvalResult>({
    queryKey: ["eval"],
    queryFn: () => api.get<EvalResult>("/eval"),
    retry: false,
    staleTime: 60_000,
  });

  const notRun =
    isError && error instanceof Error && error.message.includes("404");

  return (
    <div className="min-h-screen bg-page">
      {/* Header */}
      <header className="bg-white border-b border-slate-200 px-6 py-4 flex items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <FlaskConical className="w-6 h-6 text-primary" aria-hidden="true" />
          <h1 className="text-lg font-bold text-ink">Evaluation</h1>
        </div>
        <ModeBadge />
      </header>

      <main className="max-w-5xl mx-auto px-6 py-8 flex flex-col gap-8">
        {isLoading && (
          <p className="text-ink-muted text-sm text-center py-16">Loading…</p>
        )}

        {notRun && <RunPrompt />}

        {isError && !notRun && (
          <p className="text-danger text-sm text-center py-8">
            Could not load evaluation results.
          </p>
        )}

        {data && (
          <>
            <LanguageColumns languages={data.languages} generatedAt={data.generated_at} />
            <Summary summary={data.summary} generatedAt={data.generated_at} />
            <ResultsTable rows={data.rows} />
          </>
        )}
      </main>
    </div>
  );
}

const LANGUAGE_ORDER: EvalLanguage[] = ["hi", "hr", "pa", "mr"];

const pct = (v: number | null) => (v == null ? "—" : `${Math.round(v * 100)}%`);

function ScoreBlock({ title, note, score }: { title: string; note: string; score: EvalScore | null }) {
  if (!score) return null;
  return (
    <div className="flex flex-col gap-1">
      <p className="text-xs font-semibold uppercase tracking-wide text-ink-muted">{title}</p>
      <p className="text-3xl font-bold text-ink">{pct(score.recall)}</p>
      <p className="text-xs text-ink-muted">
        {score.found}/{score.items} found in {score.rows} sentences · {score.false_positives} wrong
      </p>
      <p className="text-xs text-ink-muted">{note}</p>
    </div>
  );
}

function LanguageColumn({ lang, result }: { lang: EvalLanguage; result: EvalLanguageResult }) {
  const failing = [
    ...result.everyday.failing,
    ...result.filler.failing,
    ...result.speech.failing,
    ...(result.dataset?.failing ?? []),
    ...result.negatives.failing,
  ];
  const fp = result.everyday.false_per_100;
  return (
    <div className="flex flex-col gap-5 rounded-2xl border border-slate-200 bg-white p-6">
      <h2 lang={htmlLangFor(lang)} className="text-lg font-bold text-ink">
        {LANGUAGE_NAMES[lang]}
      </h2>
      <div className="flex flex-col gap-1">
        <p className="text-xs font-semibold uppercase tracking-wide text-ink-muted">False symptoms per 100 everyday sentences</p>
        <p className={`text-4xl font-bold ${fp ? "text-danger" : "text-done"}`}>{fp ?? "—"}</p>
        <p className="text-xs text-ink-muted">
          {result.everyday.false_symptoms} found in {result.everyday.rows} ordinary sentences with no symptom (must be 0)
        </p>
      </div>
      <ScoreBlock title="Complaints with filler words" note="Only the listed symptom may appear" score={result.filler} />
      <ScoreBlock title="Spoken sentences" note="Written by an AI, first person" score={result.speech} />
      <ScoreBlock title="Dataset recall" note="A regression guard: the words were mined from these rows" score={result.dataset} />
      <div className="flex flex-col gap-1">
        <p className="text-xs font-semibold uppercase tracking-wide text-ink-muted">Sentences with no symptom</p>
        <p className={`text-3xl font-bold ${result.negatives.false_positives ? "text-danger" : "text-done"}`}>
          {result.negatives.false_positives}/{result.negatives.rows}
        </p>
        <p className="text-xs text-ink-muted">matched something (should be 0)</p>
      </div>
      {failing.length > 0 && (
        <details className="text-xs text-ink-muted">
          <summary className="cursor-pointer font-semibold text-ink">Failing rows ({failing.length})</summary>
          <ul className="mt-2 flex max-h-72 flex-col gap-2 overflow-y-auto">
            {failing.slice(0, 60).map((f, i) => (
              <li key={`${f.id}-${i}`} className="rounded-lg bg-slate-50 p-2">
                <span lang={htmlLangFor(lang)} className="font-devanagari text-sm text-ink">{f.sentence}</span>
                <br />
                {f.missed.length > 0 && <>missed: {f.missed.join(", ")} </>}
                {f.extra.length > 0 && <>wrong: {f.extra.join(", ")}</>}
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}

function LanguageColumns({ languages, generatedAt }: { languages: EvalResult["languages"]; generatedAt: string }) {
  return (
    <section className="flex flex-col gap-3" aria-label="Scores by language">
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {LANGUAGE_ORDER.map((lang) => (
          <LanguageColumn key={lang} lang={lang} result={languages[lang]} />
        ))}
      </div>
      <p className="text-xs text-ink-muted">
        Generated {new Date(generatedAt).toLocaleString()}. Every word list is unverified until a native speaker has
        read it.
      </p>
    </section>
  );
}

function RunPrompt() {
  return (
    <div className="rounded-2xl bg-white border border-slate-200 p-8 flex flex-col gap-4 items-center text-center max-w-lg mx-auto">
      <Terminal className="w-12 h-12 text-ink-muted" aria-hidden="true" />
      <h2 className="text-base font-semibold text-ink">Run the evaluation script first</h2>
      <p className="text-sm text-ink-muted leading-relaxed">
        No results found. Run this command from the project root, then reload:
      </p>
      <code className="bg-slate-100 text-ink font-mono text-sm rounded-lg px-4 py-3 w-full text-left select-all">
        python server/scripts/run_eval.py
      </code>
      <p className="text-xs text-ink-muted">
        Results are saved to <code className="bg-slate-100 px-1 rounded">var/eval.json</code>.
      </p>
    </div>
  );
}

function Summary({
  summary,
  generatedAt,
}: {
  summary: EvalResult["summary"];
  generatedAt: string;
}) {
  const lsPct = Math.round(summary.lakshan_setu_accuracy * 100);
  const plainPct = Math.round(summary.plain_translation_accuracy * 100);
  const gain = lsPct - plainPct;

  return (
    <div className="flex flex-col gap-4">
      {/* Two metric cards */}
      <div className="grid grid-cols-2 gap-4">
        <div className="bg-white rounded-2xl border-2 border-primary p-6 flex flex-col gap-2">
          <p className="text-xs font-semibold text-ink-muted uppercase tracking-wide">
            Lakshan Setu
          </p>
          <p className="text-4xl font-bold text-primary">
            {summary.lakshan_setu_correct}/{summary.total}
          </p>
          <p className="text-2xl font-semibold text-primary">{lsPct}%</p>
          <p className="text-xs text-ink-muted">symptoms correctly identified</p>
        </div>
        <div className="bg-white rounded-2xl border border-slate-200 p-6 flex flex-col gap-2">
          <p className="text-xs font-semibold text-ink-muted uppercase tracking-wide">
            Plain Translation
          </p>
          <p className="text-4xl font-bold text-ink">
            {summary.plain_translation_correct}/{summary.total}
          </p>
          <p className="text-2xl font-semibold text-ink">{plainPct}%</p>
          <p className="text-xs text-ink-muted">symptoms correctly identified</p>
        </div>
      </div>

      {/* Gain callout */}
      {gain > 0 && (
        <div className="rounded-xl bg-teal-50 border border-teal-200 px-5 py-4 text-sm text-primary font-medium">
          Lakshan Setu identified <strong>{gain} percentage points more</strong> symptoms
          than plain translation on the same sentences.
        </div>
      )}

      <p className="text-xs text-ink-muted text-right">
        Generated {new Date(generatedAt).toLocaleString()}
      </p>
    </div>
  );
}

function ResultsTable({ rows }: { rows: EvalRow[] }) {
  return (
    <div className="bg-white rounded-2xl border border-slate-200 overflow-hidden">
      <div className="px-5 py-4 border-b border-slate-100">
        <p className="text-sm font-semibold text-ink">
          The first 30 Haryanvi sentences, against plain translation ({rows.length})
        </p>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-slate-50 text-xs uppercase tracking-wide text-ink-muted">
              <th className="text-left px-4 py-3 font-semibold w-8">#</th>
              <th className="text-left px-4 py-3 font-semibold">Sentence</th>
              <th className="text-left px-4 py-3 font-semibold">Expected</th>
              <th className="text-left px-4 py-3 font-semibold">Lakshan Setu</th>
              <th className="text-left px-4 py-3 font-semibold">Plain Translation</th>
              <th className="text-center px-4 py-3 font-semibold">LS ✓</th>
              <th className="text-center px-4 py-3 font-semibold">PT ✓</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row, i) => (
              <tr
                key={row.id}
                className={`border-t border-slate-100 ${
                  i % 2 === 0 ? "" : "bg-slate-50/50"
                }`}
              >
                <td className="px-4 py-3 text-ink-muted text-xs">{i + 1}</td>
                <td className="px-4 py-3 font-devanagari text-base text-ink leading-snug max-w-[200px]">
                  {row.sentence}
                </td>
                <td className="px-4 py-3 text-xs text-ink-muted max-w-[140px]">
                  {row.expected_codes.map((c) => (
                    <span
                      key={c}
                      className="inline-block bg-slate-100 rounded px-1.5 py-0.5 mr-1 mb-1"
                    >
                      {c.replace(/_/g, " ")}
                    </span>
                  ))}
                </td>
                <td className="px-4 py-3 max-w-[160px]">
                  {row.lakshan_setu_found.length === 0 ? (
                    <span className="text-xs text-ink-muted italic">none</span>
                  ) : (
                    row.lakshan_setu_found.map((c) => (
                      <span
                        key={c}
                        className={`inline-block rounded px-1.5 py-0.5 mr-1 mb-1 text-xs ${
                          row.expected_codes.includes(c)
                            ? "bg-teal-100 text-teal-800"
                            : "bg-amber-100 text-amber-800"
                        }`}
                      >
                        {c.replace(/_/g, " ")}
                      </span>
                    ))
                  )}
                </td>
                <td className="px-4 py-3 text-xs text-ink-muted max-w-[200px] leading-snug">
                  {row.plain_translation}
                </td>
                <td className="px-4 py-3 text-center">
                  {row.correct ? (
                    <Check className="w-5 h-5 text-done mx-auto" aria-label="Correct" />
                  ) : (
                    <X className="w-5 h-5 text-danger mx-auto" aria-label="Incorrect" />
                  )}
                </td>
                <td className="px-4 py-3 text-center">
                  {row.plain_correct ? (
                    <Check className="w-5 h-5 text-done mx-auto" aria-label="Correct" />
                  ) : (
                    <X className="w-5 h-5 text-danger mx-auto" aria-label="Incorrect" />
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
