const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";
const TOKEN_KEY = "foms_demo_token";
const REQUEST_TIMEOUT_MS = 15000;

export const SESSION_EXPIRED_EVENT = "foms:session-expired";

export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.status = status;
    this.detail = detail;
  }
}

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function parseErrorDetail(res: Response, path: string): Promise<string> {
  let rawText = "";
  try {
    rawText = await res.text();
    if (rawText) {
      const body = JSON.parse(rawText);
      if (typeof body?.detail === "string") {
        return body.detail;
      }
      if (Array.isArray(body?.detail)) {
        return body.detail
          .map((d: { loc?: string[]; msg?: string }) =>
            `${(d.loc || []).join(".")}: ${d.msg || "Invalid value"}`
          )
          .join("; ");
      }
      if (typeof body?.message === "string") {
        return body.message;
      }
    }
  } catch {
    // Non-JSON response body (e.g., proxy 502/504 or HTML 404/500)
  }

  if (res.status === 401 && path !== "/auth/login") {
    return "Your session has expired. Please sign in again.";
  }
  if (res.status === 404) {
    return `Authentication/API endpoint not found (${API_BASE}${path}, HTTP 404).`;
  }
  if (res.status === 502 || res.status === 503 || res.status === 504) {
    return "Authentication service or database is temporarily unavailable (HTTP " + res.status + ").";
  }
  const snippet = rawText.replace(/<[^>]+>/g, " ").trim().slice(0, 160);
  const statusLabel = `HTTP ${res.status}${res.statusText ? ` ${res.statusText}` : ""}`;
  return snippet
    ? `Server error (${statusLabel}): ${snippet}`
    : `Server error (${statusLabel}). Please check backend logs.`;
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(init.headers);
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (!(init.body instanceof FormData) && !headers.has("Content-Type") && init.body) {
    headers.set("Content-Type", "application/json");
  }

  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers,
      signal: init.signal || controller.signal,
    });
  } catch (err) {
    window.clearTimeout(timer);
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new ApiError(408, "Authentication request timed out. Server may be cold-starting—please retry.");
    }
    throw new ApiError(
      0,
      "Network connection problem: unable to reach the backend API service."
    );
  } finally {
    window.clearTimeout(timer);
  }

  if (!res.ok) {
    if (res.status === 401 && path !== "/auth/login" && path !== "/auth/me") {
      setStoredToken(null);
      window.dispatchEvent(new CustomEvent(SESSION_EXPIRED_EVENT));
    }
    const detail = await parseErrorDetail(res, path);
    throw new ApiError(res.status, detail);
  }

  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

export async function apiDownload(path: string, filename: string): Promise<void> {
  const token = getStoredToken();
  const headers = new Headers();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const res = await fetch(`${API_BASE}${path}`, { headers });
  if (!res.ok) {
    throw new ApiError(res.status, await parseErrorDetail(res, path));
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
