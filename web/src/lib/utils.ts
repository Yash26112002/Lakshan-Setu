import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

/** A server timestamp (UTC, ISO 8601) as a 24-hour "HH:MM" in this device's own time zone, e.g. "01:10". */
export function clockTime(iso: string): string {
  // A timestamp without a zone is UTC: never let the browser read it as local time.
  const hasZone = /(?:Z|[+-]\d{2}:?\d{2})$/i.test(iso);
  const d = new Date(hasZone ? iso : `${iso}Z`);
  return `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
}
