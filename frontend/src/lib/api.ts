/**
 * Hardened Cookie-Only API Client
 * SECURITY INVARIANT: JWT access and refresh tokens are NEVER stored in localStorage or sessionStorage.
 * Authentication relies strictly on HttpOnly SameSite=Strict cookies + Double-Submit X-CSRF-Token header.
 */

const STATE_MUTATING_METHODS = new Set(["POST", "PUT", "PATCH", "DELETE"]);
const CSRF_COOKIE_NAME = "ainguard_csrf";

let memoryCsrfToken: string | null = null;
let inflightRefresh: Promise<boolean> | null = null;

export class ApiError extends Error {
  readonly status: number;
  readonly detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

export function setCsrfToken(token: string | null): void {
  memoryCsrfToken = token;
}

export function getCsrfToken(): string | null {
  if (typeof document !== "undefined" && document.cookie) {
    const match = document.cookie
      .split("; ")
      .find((entry) => entry.startsWith(`${CSRF_COOKIE_NAME}=`));
    if (match) {
      return decodeURIComponent(match.split("=").slice(1).join("="));
    }
  }
  return memoryCsrfToken;
}

async function parseErrorDetail(resp: Response): Promise<string> {
  try {
    const body = await resp.json();
    if (typeof body?.detail === "string") {
      return body.detail;
    }
    if (Array.isArray(body?.detail)) {
      return body.detail.map((d: { msg?: string }) => d.msg ?? "Validation error").join("; ");
    }
  } catch {
    // Ignore non-JSON error body
  }
  return `HTTP ${resp.status}`;
}

export async function refreshAuthSession(): Promise<boolean> {
  if (inflightRefresh) {
    return inflightRefresh;
  }

  inflightRefresh = (async () => {
    try {
      const headers: Record<string, string> = {};
      const csrf = getCsrfToken();
      if (csrf) {
        headers["X-CSRF-Token"] = csrf;
      }
      const resp = await fetch("/api/v1/auth/refresh", {
        method: "POST",
        credentials: "include",
        headers,
      });
      if (!resp.ok) {
        memoryCsrfToken = null;
        return false;
      }
      const data = (await resp.json()) as { csrf_token?: string };
      if (data.csrf_token) {
        memoryCsrfToken = data.csrf_token;
      }
      return true;
    } catch {
      return false;
    } finally {
      inflightRefresh = null;
    }
  })();

  return inflightRefresh;
}

export async function apiFetch<T>(
  path: string,
  init: RequestInit = {},
  allowRefreshRetry = true,
): Promise<T> {
  const method = (init.method ?? "GET").toUpperCase();
  const headers = new Headers(init.headers ?? {});

  if (init.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  if (STATE_MUTATING_METHODS.has(method)) {
    const csrf = getCsrfToken();
    if (csrf && !headers.has("X-CSRF-Token")) {
      headers.set("X-CSRF-Token", csrf);
    }
  }

  const resp = await fetch(path, {
    ...init,
    method,
    headers,
    credentials: "include",
  });

  if (
    resp.status === 401 &&
    allowRefreshRetry &&
    !path.endsWith("/auth/login") &&
    !path.endsWith("/auth/refresh")
  ) {
    const refreshed = await refreshAuthSession();
    if (refreshed) {
      return apiFetch<T>(path, init, false);
    }
  }

  if (!resp.ok) {
    throw new ApiError(resp.status, await parseErrorDetail(resp));
  }

  if (resp.status === 204) {
    return undefined as T;
  }

  return (await resp.json()) as T;
}
