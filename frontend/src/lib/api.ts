const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";
const TOKEN_KEY = "foms_demo_token";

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

async function parseErrorDetail(res: Response): Promise<string> {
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
  const snippet = rawText.replace(/<[^>]+>/g, " ").trim().slice(0, 160);
  const statusLabel = `HTTP ${res.status}${res.statusText ? ` ${res.statusText}` : ""}`;
  return snippet ? `${statusLabel}: ${snippet}` : `${statusLabel} — Request failed`;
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

  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers,
    });
  } catch {
    throw new ApiError(
      0,
      "Unable to reach the backend API server. Start FastAPI on port 8000 (local) or check deployment routing."
    );
  }

  if (!res.ok) {
    const detail = await parseErrorDetail(res);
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
    throw new ApiError(res.status, await parseErrorDetail(res));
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
