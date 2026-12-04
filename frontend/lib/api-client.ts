const API_BASE =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";
const CSRF_COOKIE_NAME =
  process.env.NEXT_PUBLIC_AUTH_CSRF_COOKIE_NAME || "aitip_csrf_token";
const CSRF_HEADER_NAME =
  process.env.NEXT_PUBLIC_AUTH_CSRF_HEADER_NAME || "X-CSRF-Token";

let refreshInFlight: Promise<boolean> | null = null;

class ApiClientError extends Error {
  status: number;
  body: unknown;

  constructor(status: number, body: unknown) {
    const message =
      typeof body === "object" && body !== null && "message" in body
        ? String((body as Record<string, unknown>).message)
        : typeof body === "object" && body !== null && "detail" in body
          ? String((body as Record<string, unknown>).detail)
        : `Request failed with status ${status}`;
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.body = body;
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const { clearTokens, getAccessToken, getCookieValue } = await import(
    "@/features/auth/token-storage"
  );

  const headers = new Headers(options.headers);
  if (!headers.has("Content-Type") && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  const accessToken = getAccessToken();
  if (accessToken) {
    headers.set("Authorization", `Bearer ${accessToken}`);
  }

  if (path === "/auth/refresh" || path === "/auth/logout") {
    const csrfToken = getCookieValue(CSRF_COOKIE_NAME);
    if (csrfToken) {
      headers.set(CSRF_HEADER_NAME, csrfToken);
    }
  }

  let response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    credentials: "include",
  });

  const shouldTryRefresh =
    response.status === 401 &&
    !!accessToken &&
    !path.startsWith("/auth/login") &&
    !path.startsWith("/auth/register") &&
    !path.startsWith("/auth/refresh");

  if (shouldTryRefresh) {
    const refreshed = await ensureSingleFlightRefresh();
    if (refreshed) {
      const nextAccessToken = getAccessToken();
      if (nextAccessToken) {
        headers.set("Authorization", `Bearer ${nextAccessToken}`);
      } else {
        headers.delete("Authorization");
      }
      response = await fetch(`${API_BASE}${path}`, {
        ...options,
        headers,
        credentials: "include",
      });
    } else {
      clearTokens();
    }
  }

  if (!response.ok) {
    let body: unknown;
    try {
      body = await response.json();
    } catch {
      body = { message: response.statusText };
    }
    throw new ApiClientError(response.status, body);
  }

  return response.json() as Promise<T>;
}

async function ensureSingleFlightRefresh(): Promise<boolean> {
  if (!refreshInFlight) {
    refreshInFlight = silentRefresh().finally(() => {
      refreshInFlight = null;
    });
  }

  return refreshInFlight;
}

async function silentRefresh(): Promise<boolean> {
  const { clearTokens, getCookieValue, setAccessToken } = await import(
    "@/features/auth/token-storage"
  );

  const csrfToken = getCookieValue(CSRF_COOKIE_NAME);
  if (!csrfToken) {
    clearTokens();
    return false;
  }

  try {
    const res = await fetch(`${API_BASE}/auth/refresh`, {
      method: "POST",
      headers: { [CSRF_HEADER_NAME]: csrfToken },
      credentials: "include",
    });
    if (!res.ok) {
      clearTokens();
      return false;
    }
    const data = await res.json();
    setAccessToken(data.access_token);
    return true;
  } catch {
    clearTokens();
    return false;
  }
}

export const api = {
  get: <T>(path: string) => request<T>(path),
  post: <T>(path: string, body?: unknown) =>
    request<T>(path, {
      method: "POST",
      body: body ? JSON.stringify(body) : undefined,
    }),
  patch: <T>(path: string, body?: unknown) =>
    request<T>(path, {
      method: "PATCH",
      body: body ? JSON.stringify(body) : undefined,
    }),
  put: <T>(path: string, body?: unknown) =>
    request<T>(path, {
      method: "PUT",
      body: body ? JSON.stringify(body) : undefined,
    }),
  delete: <T>(path: string) => request<T>(path, { method: "DELETE" }),
  upload: <T>(path: string, formData: FormData) =>
    request<T>(path, { method: "POST", body: formData }),
};

export { ApiClientError };
