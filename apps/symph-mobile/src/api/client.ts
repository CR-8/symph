import * as SecureStore from "expo-secure-store";

const STORAGE_KEY = "symph_auth_tokens";

let baseUrl = "http://localhost:8000/api/v1";
let tokens: { access_token: string; refresh_token: string } | null = null;

export function configureClient(url: string) {
  baseUrl = url.replace(/\/+$/, "") + "/api/v1";
}

export async function loadTokens() {
  try {
    const stored = await SecureStore.getItemAsync(STORAGE_KEY);
    if (stored) {
      tokens = JSON.parse(stored);
    }
  } catch {}
}

export async function saveTokens(t: { access_token: string; refresh_token: string } | null) {
  tokens = t;
  if (t) {
    await SecureStore.setItemAsync(STORAGE_KEY, JSON.stringify(t));
  } else {
    await SecureStore.deleteItemAsync(STORAGE_KEY);
  }
}

export function getTokens() {
  return tokens;
}

class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  authenticated = false,
): Promise<T> {
  const url = `${baseUrl}${path}`;
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };

  if (authenticated && tokens?.access_token) {
    headers["Authorization"] = `Bearer ${tokens.access_token}`;
  }

  const response = await fetch(url, { ...options, headers });

  if (response.status === 401 && tokens?.refresh_token) {
    const refreshed = await refreshTokens();
    if (refreshed) {
      headers["Authorization"] = `Bearer ${tokens.access_token}`;
      const retry = await fetch(url, { ...options, headers });
      if (!retry.ok) {
        throw new ApiError(retry.status, await retry.text());
      }
      return retry.json();
    }
    await saveTokens(null);
    throw new ApiError(401, "Session expired");
  }

  if (!response.ok) {
    const text = await response.text();
    throw new ApiError(response.status, text);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json();
}

async function refreshTokens(): Promise<boolean> {
  try {
    const response = await fetch(`${baseUrl}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: tokens!.refresh_token }),
    });
    if (!response.ok) return false;
    const data = await response.json();
    await saveTokens(data);
    return true;
  } catch {
    return false;
  }
}

export const api = {
  get: <T>(path: string, authenticated = false) =>
    request<T>(path, { method: "GET" }, authenticated),

  post: <T>(path: string, body?: unknown, authenticated = false) =>
    request<T>(path, { method: "POST", body: body ? JSON.stringify(body) : undefined }, authenticated),

  put: <T>(path: string, body?: unknown, authenticated = false) =>
    request<T>(path, { method: "PUT", body: body ? JSON.stringify(body) : undefined }, authenticated),

  delete: <T>(path: string, authenticated = false) =>
    request<T>(path, { method: "DELETE" }, authenticated),
};
