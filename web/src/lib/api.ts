// Typed fetch helpers for every API endpoint. Mirrors server/app/schemas.py.
import { getDoctorToken, getStoredVisit } from "./auth";

const BASE = "/api";

export class ApiError extends Error {
  status: number;
  /** The rest of the error body, e.g. attempts_left or retry_after on the sign-up code calls. */
  data: Record<string, unknown>;
  constructor(status: number, message: string, data: Record<string, unknown> = {}) {
    super(message);
    this.status = status;
    this.data = data;
  }
}

/** Who is calling, as headers: the signed-in doctor, and the patient's own visit. For fetch calls that do not go
 *  through `api` (speech). The server decides what each one may do. */
export function authHeaders(): Record<string, string> {
  const headers: Record<string, string> = {};
  const doctor = getDoctorToken();
  if (doctor) headers.Authorization = `Bearer ${doctor}`;
  const visit = getStoredVisit();
  if (visit) {
    headers["X-Visit-Id"] = String(visit.id);
    headers["X-Visit-Token"] = visit.token;
  }
  return headers;
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const token = getDoctorToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (path.startsWith("/sessions/")) {
    // Patient-side calls carry the visit's secret (the number in the address is not enough).
    const visit = getStoredVisit();
    if (visit) headers["X-Visit-Token"] = visit.token;
  }

  const res = await fetch(`${BASE}${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });

  if (!res.ok) {
    let message = `${method} ${path} failed (${res.status})`;
    let extra: Record<string, unknown> = {};
    try {
      const data = (await res.json()) as { detail?: unknown };
      extra = data as Record<string, unknown>;
      if (typeof data.detail === "string") message = data.detail;
      else if (Array.isArray(data.detail)) {
        message = data.detail
          .map((d: { msg?: string }) => d.msg ?? "")
          .filter(Boolean)
          .join(", ");
      }
    } catch {
      /* body was not JSON */
    }
    if (res.status === 401 && token) {
      window.dispatchEvent(new Event("ls:doctor-signed-out"));
    }
    throw new ApiError(res.status, message, extra);
  }
  return res.json() as Promise<T>;
}

export const api = {
  get: <T>(path: string) => request<T>("GET", path),
  post: <T>(path: string, body?: unknown) => request<T>("POST", path, body),
  patch: <T>(path: string, body: unknown) => request<T>("PATCH", path, body),
  del: <T>(path: string) => request<T>("DELETE", path),
};
