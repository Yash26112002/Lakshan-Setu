import type { QueueEntry } from "@/lib/types";
import { cn } from "@/lib/utils";

export function statusText(e: Pick<QueueEntry, "status" | "awaiting_answer" | "doctor_name">): string {
  switch (e.status) {
    case "intake":
    case "follow_up":
      return "Speaking now";
    case "waiting":
      return "Waiting";
    case "in_consult":
      return e.awaiting_answer ? "Waiting for answer" : "In consult";
    case "done":
      return "Prescription sent";
    default:
      return "Closed";
  }
}

export function StatusPill({ entry, className }: { entry: Pick<QueueEntry, "status" | "awaiting_answer" | "doctor_name">; className?: string }) {
  const s = entry.status;
  const tone =
    s === "intake" || s === "follow_up"
      ? "bg-canvas text-ink-muted"
      : s === "waiting"
        ? "bg-marigold-soft text-marigold-deep"
        : s === "in_consult"
          ? "bg-stamp-soft text-stamp"
          : s === "done"
            ? "bg-done-soft text-done"
            : "bg-canvas text-ink-faint";
  const live = s === "intake" || s === "follow_up" || (s === "in_consult" && entry.awaiting_answer);
  return (
    <span className={cn("inline-flex items-center gap-1.5 whitespace-nowrap rounded-full px-2.5 py-0.5 text-[13px] font-semibold", tone, className)}>
      {live && (
        <span className="relative flex h-2 w-2">
          <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-current opacity-50" />
          <span className="relative inline-flex h-2 w-2 rounded-full bg-current" />
        </span>
      )}
      {statusText(entry)}
    </span>
  );
}

export function UrgentStamp({ className }: { className?: string }) {
  return (
    <span className={cn("-rotate-3 inline-block rounded-md border-2 border-alert px-1.5 text-[12px] font-bold leading-5 text-alert", className)}>
      See first
    </span>
  );
}

export function demographics(e: { age: number | null; sex: string | null }): string {
  const sex = e.sex === "M" ? "M" : e.sex === "F" ? "F" : e.sex === "O" ? "Other" : "";
  return [e.age != null ? `${e.age} y` : "", sex].filter(Boolean).join(", ");
}
