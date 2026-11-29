// Typed fetch helpers for every API endpoint. Mirrors server/app/schemas.py.
import { getDoctorToken } from "./auth";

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

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const token = getDoctorToken();
  if (token) headers.Authorization = `Bearer ${token}`;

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
