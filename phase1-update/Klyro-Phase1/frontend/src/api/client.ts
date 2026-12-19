export const API_BASE_URL: string =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, "") ||
  "http://127.0.0.1:8000";

export type ApiErrorKind = "network" | "not_found" | "validation" | "unavailable" | "http" | "shape";

export class ApiError extends Error {
  kind: ApiErrorKind;
  status: number;
  fieldErrors: Record<string, string>;

  constructor(kind: ApiErrorKind, status: number, message: string, fieldErrors: Record<string, string> = {}) {
    super(message);
    this.name = "ApiError";
    this.kind = kind;
    this.status = status;
    this.fieldErrors = fieldErrors;
  }
}

/** FastAPI 422 bodies look like { detail: [{ loc: ["body","title"], msg }] }. */
function parseValidation(body: unknown): { message: string; fields: Record<string, string> } {
  const fields: Record<string, string> = {};
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (Array.isArray(detail)) {
    for (const item of detail) {
      const loc = (item as { loc?: unknown[] }).loc;
      const msg = (item as { msg?: string }).msg;
      const key = Array.isArray(loc) ? String(loc[loc.length - 1]) : "";
      if (key && msg) fields[key] = msg;
    }
    return { message: "The backend rejected some fields.", fields };
  }
  if (typeof detail === "string") return { message: detail, fields };
  return { message: "The backend rejected the request.", fields };
}

export async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers: {
        Accept: "application/json",
        ...(localStorage.getItem("klyro_token")
          ? { Authorization: `Bearer ${localStorage.getItem("klyro_token")}` }
          : {}),
        ...(init.body ? { "Content-Type": "application/json" } : {}),
        ...init.headers,
      },
    });
  } catch {
    throw new ApiError("network", 0, `Cannot reach the backend at ${API_BASE_URL}. Check that it is running and that CORS allows this origin.`);
  }

  let body: unknown = null;
  const text = await res.text();
  if (text) {
    try {
      body = JSON.parse(text);
    } catch {
      body = text;
    }
  }

  if (res.ok) return body as T;

  if (res.status === 404) throw new ApiError("not_found", 404, "The backend has no record or endpoint at this address.");
  if (res.status === 422) {
    const v = parseValidation(body);
    throw new ApiError("validation", 422, v.message, v.fields);
  }
  if (res.status === 503) {
    const detail = (body as { detail?: string } | null)?.detail;
    throw new ApiError("unavailable", 503, typeof detail === "string" ? detail : "The backend or Geniffy is unavailable.");
  }
  const detail = (body as { detail?: string } | null)?.detail;
  throw new ApiError("http", res.status, typeof detail === "string" ? detail : `Request failed with status ${res.status}.`);
}
