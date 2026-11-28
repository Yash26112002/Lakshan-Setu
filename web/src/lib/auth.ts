// Doctor sign-in token and the patient's current visit, kept in this browser.
import type { PatientLang } from "./types";

const DOCTOR_TOKEN = "ls.doctor.token";
const PATIENT_VISIT = "ls.patient.visit";

function read(key: string): string | null {
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null;
  }
}

function write(key: string, value: string | null): void {
  try {
    if (value === null) window.localStorage.removeItem(key);
    else window.localStorage.setItem(key, value);
  } catch {
    /* storage unavailable (private mode): the session lasts until reload */
  }
}

export function getDoctorToken(): string | null {
  return read(DOCTOR_TOKEN);
}

export function setDoctorToken(token: string | null): void {
  write(DOCTOR_TOKEN, token);
}

export interface StoredVisit {
  id: number;
  token_no: number;
  name: string;
  language: PatientLang;
}

export function getStoredVisit(): StoredVisit | null {
  const raw = read(PATIENT_VISIT);
  if (!raw) return null;
  try {
    const visit = JSON.parse(raw) as Partial<StoredVisit> & Pick<StoredVisit, "id" | "token_no" | "name">;
    return { ...visit, language: visit.language ?? "hi" };
  } catch {
    return null;
  }
}

export function setStoredVisit(visit: StoredVisit | null): void {
  write(PATIENT_VISIT, visit ? JSON.stringify(visit) : null);
}
