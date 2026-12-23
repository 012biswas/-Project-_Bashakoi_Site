import createClient, { type Middleware } from "openapi-fetch";

import type { paths } from "@/api/schema";
import { useAuthStore } from "@/shared/stores/authStore";

export const API_BASE = "/api/v1";

/** Absolute so it also resolves under Node (tests); same-origin in the browser. */
const baseUrl = `${window.location.origin}${API_BASE}`;

export const client = createClient<paths>({
  baseUrl,
  credentials: "include",
  // Look fetch up per call (not at import time) so test mocks can replace it.
  fetch: (request) => globalThis.fetch(request),
});

const NO_REFRESH = ["/auth/login", "/auth/signup", "/auth/refresh", "/auth/mfa/verify"];

let refreshing: Promise<string | null> | null = null;

/** One refresh at a time: parallel 401s all wait for the same call. */
export function refreshAccessToken(): Promise<string | null> {
  refreshing ??= (async () => {
    try {
      const res = await fetch(`${baseUrl}/auth/refresh`, {
        method: "POST",
        credentials: "include",
      });
      if (!res.ok) return null;
      const data = (await res.json()) as { access_token?: string | null; user?: never };
      if (!data.access_token) return null;
      useAuthStore.getState().setToken(data.access_token);
      return data.access_token;
    } catch {
      return null;
    } finally {
      refreshing = null;
    }
  })();
  return refreshing;
}

const retryable = new Map<string, Request>();

async function errorCode(response: Response): Promise<string | undefined> {
  try {
    const body = (await response.clone().json()) as { error?: { code?: string } };
    return body.error?.code;
  } catch {
    return undefined;
  }
}

export const sessionMiddleware: Middleware = {
  onRequest({ request, id }) {
    const token = useAuthStore.getState().token;
    if (token) request.headers.set("Authorization", `Bearer ${token}`);
    retryable.set(id, request.clone());
    return request;
  },
  async onResponse({ request, response, id }) {
    const original = retryable.get(id);
    retryable.delete(id);
    const path = new URL(request.url, window.location.origin).pathname.replace(API_BASE, "");
    const store = useAuthStore.getState();

    if (response.status === 401 && original && !NO_REFRESH.includes(path)) {
      const token = await refreshAccessToken();
      if (token) {
        original.headers.set("Authorization", `Bearer ${token}`);
        return fetch(original);
      }
      store.clear();
      return response;
    }
    if (response.status === 403) {
      const code = await errorCode(response);
      if (code === "auth.eula_required") store.setEulaRequired(true);
      if (code === "auth.account_blocked") {
        store.clear();
        store.setBlocked(true);
      }
    }
    return response;
  },
  onError({ id }) {
    retryable.delete(id);
  },
};

client.use(sessionMiddleware);
