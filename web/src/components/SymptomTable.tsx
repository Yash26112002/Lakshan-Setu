import { useState } from "react";
import { Check, Pencil, X } from "lucide-react";
import type { FindingOut, PatientLang } from "@/lib/types";
import { PatientQuote } from "./PatientQuote";
import { htmlLangFor } from "@/i18n";

interface SymptomTableProps {
  findings: FindingOut[];
  language?: PatientLang;
  onEdit?: (id: number, patch: { label_en?: string; duration?: string }) => void;
}

function EditableCell({
  value,
  onSave,
}: {
  value: string;
  onSave: (v: string) => void;
}) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(value);

  if (!editing) {
    return (
      <span className="group inline-flex items-center gap-1.5">
        <span>{value}</span>
        <button
          type="button"
          onClick={() => {
            setDraft(value);
            setEditing(true);
          }}
          className="opacity-0 group-hover:opacity-100 transition-opacity"
          aria-label="Edit"
        >
          <Pencil className="w-3 h-3 text-ink-muted" />
        </button>
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1">
      <input
        autoFocus
        value={draft}
        onChange={(e) => setDraft(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter") {
            onSave(draft);
            setEditing(false);
          }
          if (e.key === "Escape") setEditing(false);
        }}
        className="border border-primary rounded px-1.5 py-0.5 text-sm w-full max-w-[180px] focus:outline-none focus:ring-2 focus:ring-primary/30"
      />
      <button
        type="button"
        onClick={() => {
          onSave(draft);
          setEditing(false);
        }}
        aria-label="Save"
      >
        <Check className="w-3.5 h-3.5 text-done" />
      </button>
      <button type="button" onClick={() => setEditing(false)} aria-label="Cancel">
        <X className="w-3.5 h-3.5 text-ink-muted" />
      </button>
    </span>
  );
}

const SEVERITY_LABEL: Record<string, string> = { severe: "severe", mild: "mild" };

export function SymptomTable({ findings, language, onEdit }: SymptomTableProps) {
  const present = findings.filter((f) => !f.negated);
  const denied = findings.filter((f) => f.negated);

  if (present.length === 0 && denied.length === 0) {
    return <p className="text-sm text-ink-muted">No symptoms recorded.</p>;
  }

  return (
    <div className="flex flex-col gap-4">
      {present.length === 0 ? (
        <p className="text-sm text-ink-muted">No symptoms recorded.</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm border-collapse">
            <thead>
              <tr className="text-left text-xs text-ink-muted border-b border-slate-200">
                <th className="pb-2 pr-4 font-medium whitespace-nowrap">Symptom</th>
                <th className="pb-2 pr-4 font-medium whitespace-nowrap">Patient's words</th>
                <th className="pb-2 pr-4 font-medium whitespace-nowrap">Duration</th>
                <th className="pb-2 pr-4 font-medium whitespace-nowrap">Pattern</th>
                <th className="pb-2 font-medium whitespace-nowrap">Severity</th>
              </tr>
            </thead>
            <tbody>
              {present.map((f) => (
                <tr key={f.id} className="border-b border-slate-100 last:border-0 align-top">
                  <td className="py-3 pr-4">
                    <div className="flex flex-col gap-1">
                      {onEdit ? (
                        <EditableCell value={f.label_en} onSave={(v) => onEdit(f.id, { label_en: v })} />
                      ) : (
                        <span>{f.label_en}</span>
                      )}
                      {f.may_mean.length > 0 && (
                        <span className="text-xs text-ink-muted">May mean: {f.may_mean.join(", ").toLowerCase()}</span>
                      )}
                      {!f.verified && (
                        <span className="text-[11px] px-1.5 py-0.5 rounded bg-caution-bg text-caution border border-amber-200 w-fit">
                          unverified
                        </span>
                      )}
                    </div>
                  </td>
                  <td className="py-3 pr-4">
                    <PatientQuote language={language}>{f.patient_words}</PatientQuote>
                  </td>
                  <td className="py-3 pr-4 text-ink-muted">
                    {onEdit && f.duration != null ? (
                      <EditableCell value={f.duration} onSave={(v) => onEdit(f.id, { duration: v })} />
                    ) : (
                      <span>{f.duration ?? "—"}</span>
                    )}
                  </td>
                  <td className="py-3 pr-4 text-ink-muted">{f.pattern ?? "—"}</td>
                  <td className="py-3 text-ink-muted">{f.severity ? SEVERITY_LABEL[f.severity] ?? f.severity : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {denied.length > 0 && (
        <ul className="flex flex-col gap-1 border-t border-slate-100 pt-3 text-sm text-ink-muted">
          {denied.map((f) => (
            <li key={f.id} className="flex flex-wrap items-baseline gap-x-2">
              <span>Denies: {f.label_en.toLowerCase()}</span>
              <span className="text-xs">
                (<span lang={htmlLangFor(language ?? "hi")} className="font-devanagari">{f.patient_words}</span>)
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
