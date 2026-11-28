// Doctor sign-in token and the patient's current visit, kept in this browser.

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
}

export function getStoredVisit(): StoredVisit | null {
  const raw = read(PATIENT_VISIT);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as StoredVisit;
  } catch {
    return null;
  }
}

export function setStoredVisit(visit: StoredVisit | null): void {
  write(PATIENT_VISIT, visit ? JSON.stringify(visit) : null);
}
