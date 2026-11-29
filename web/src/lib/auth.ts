// Doctor sign-in token and the patient's current visit, kept in this browser.
import type { PatientLang } from "./types";

const DOCTOR_TOKEN = "ls.doctor.token";
const PATIENT_VISIT = "ls.patient.visit";

// Some browsers will not let a page use storage (private windows, in-app browsers, strict privacy settings): even
// touching it throws. Then the sign-in and the visit's secret are kept in memory for as long as the page stays open,
// so a patient can still get through a visit (reloading the page then starts over). Without this, the secret was
// lost the moment it was received and every call after "Next" was refused, sending the patient back to the start.
let memoryDoctorToken: string | null = null;
let memoryVisit: StoredVisit | null = null;

/** The stored text; null if nothing is stored; undefined if this browser will not let us use storage at all. */
function read(key: string): string | null | undefined {
  try {
    return window.localStorage.getItem(key);
  } catch {
    return undefined;
  }
}

function write(key: string, value: string | null): void {
  try {
    if (value === null) window.localStorage.removeItem(key);
    else window.localStorage.setItem(key, value);
  } catch {
    /* storage unavailable: the in-memory copy above carries the session */
  }
}

export function getDoctorToken(): string | null {
  const stored = read(DOCTOR_TOKEN);
  return stored === undefined ? memoryDoctorToken : stored;
}

export function setDoctorToken(token: string | null): void {
  memoryDoctorToken = token;
  write(DOCTOR_TOKEN, token);
}

export interface StoredVisit {
  id: number;
  token_no: number;
  name: string;
  language: PatientLang;
  /** The secret the server gave this visit. Every patient-side call sends it; without it the visit cannot be opened. */
  token: string;
}

export function getStoredVisit(): StoredVisit | null {
  const raw = read(PATIENT_VISIT);
  if (raw === undefined) return memoryVisit; // storage is unavailable here: use the copy kept in memory
  if (!raw) return null;
  try {
    const visit = JSON.parse(raw) as Partial<StoredVisit> & Pick<StoredVisit, "id" | "token_no" | "name">;
    // A visit saved before secrets existed cannot be opened any more: the patient simply starts again.
    if (!visit.token) return null;
    return { ...visit, token: visit.token, language: visit.language ?? "hi" };
  } catch {
    return null;
  }
}

export function setStoredVisit(visit: StoredVisit | null): void {
  memoryVisit = visit;
  write(PATIENT_VISIT, visit ? JSON.stringify(visit) : null);
}
