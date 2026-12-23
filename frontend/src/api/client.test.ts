import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it } from "vitest";

import { client } from "@/api/client";
import { server } from "@/test/server";
import { useAuthStore } from "@/shared/stores/authStore";

const user = { id: "u1", role: "tenant", full_name: "T", capabilities: [] };
const origin = window.location.origin;

beforeEach(() => {
  useAuthStore.setState({ token: "old", user, status: "ready", eulaRequired: false, blocked: false });
});

describe("session middleware", () => {
  it("sends the bearer token", async () => {
    let seen: string | null = null;
    server.use(
      http.get(`${origin}/api/v1/me`, ({ request }) => {
        seen = request.headers.get("authorization");
        return HttpResponse.json(user);
      }),
    );
    await client.GET("/me");
    expect(seen).toBe("Bearer old");
  });

  it("refreshes once on 401 and retries with the new token", async () => {
    let refreshCalls = 0;
    server.use(
      http.post(`${origin}/api/v1/auth/refresh`, () => {
        refreshCalls += 1;
        return HttpResponse.json({ access_token: "new", token_type: "bearer" });
      }),
      http.get(`${origin}/api/v1/me/dashboard`, ({ request }) =>
        request.headers.get("authorization") === "Bearer new"
          ? HttpResponse.json({ ok: true })
          : HttpResponse.json({ error: { code: "auth.unauthorized" } }, { status: 401 }),
      ),
    );
    const [a, b] = await Promise.all([
      client.GET("/me/dashboard" as never),
      client.GET("/me/dashboard" as never),
    ]);
    expect(a.response.status).toBe(200);
    expect(b.response.status).toBe(200);
    expect(refreshCalls).toBe(1);
    expect(useAuthStore.getState().token).toBe("new");
  });

  it("signs out when the refresh fails", async () => {
    server.use(
      http.post(`${origin}/api/v1/auth/refresh`, () => new HttpResponse(null, { status: 401 })),
      http.get(`${origin}/api/v1/me`, () => new HttpResponse(null, { status: 401 })),
    );
    const res = await client.GET("/me");
    expect(res.response.status).toBe(401);
    expect(useAuthStore.getState().user).toBeNull();
  });

  it("flags EULA-required and blocked accounts", async () => {
    server.use(
      http.get(`${origin}/api/v1/me`, () =>
        HttpResponse.json({ error: { code: "auth.eula_required" } }, { status: 403 }),
      ),
    );
    await client.GET("/me");
    expect(useAuthStore.getState().eulaRequired).toBe(true);

    server.use(
      http.get(`${origin}/api/v1/me`, () =>
        HttpResponse.json({ error: { code: "auth.account_blocked" } }, { status: 403 }),
      ),
    );
    await client.GET("/me");
    expect(useAuthStore.getState().blocked).toBe(true);
    expect(useAuthStore.getState().user).toBeNull();
  });
});
