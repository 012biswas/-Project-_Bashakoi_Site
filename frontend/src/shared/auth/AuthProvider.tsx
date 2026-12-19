import { useEffect, type ReactNode } from "react";

import { refreshAccessToken } from "@/api/client";
import { fetchMe } from "@/features/auth/api";
import { useAuthStore } from "@/shared/stores/authStore";

/**
 * On load the access token is gone (memory only), so trade the httpOnly refresh cookie
 * for a new one, then load /me. Failure just means "signed out".
 */
export function AuthProvider({ children }: { children: ReactNode }) {
  useEffect(() => {
    let cancelled = false;
    const store = useAuthStore.getState();

    async function boot() {
      store.setStatus("loading");
      const token = await refreshAccessToken();
      if (!token) {
        if (!cancelled) store.clear();
        return;
      }
      try {
        const me = await fetchMe();
        if (cancelled) return;
        store.setUser(me);
        store.setEulaRequired(me.eula_required ?? false);
      } catch {
        if (!cancelled) store.clear();
      }
    }

    void boot();
    return () => {
      cancelled = true;
    };
  }, []);

  return children;
}
