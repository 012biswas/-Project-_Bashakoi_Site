import createClient from "openapi-fetch";

import type { paths } from "@/api/schema";
import { useAuthStore } from "@/shared/stores/authStore";

export const client = createClient<paths>({
  baseUrl: "/api/v1",
  credentials: "include",
});

client.use({
  onRequest({ request }) {
    const token = useAuthStore.getState().token;
    if (token) {
      request.headers.set("Authorization", `Bearer ${token}`);
    }
    return request;
  },
  async onResponse({ response }) {
    // I1: on 401 once → POST /auth/refresh, store token, retry; else logout
    return response;
  },
});
