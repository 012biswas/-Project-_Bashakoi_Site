import { useEffect, type ReactNode } from "react";

import { fetchMe } from "@/features/auth/api";
import { useAuthStore } from "@/shared/stores/authStore";

/** Re-checks a persisted access token with GET /me on load. */
export function AuthProvider({ children }: { children: ReactNode }) {
  const token = useAuthStore((state) => state.token);
  const setUser = useAuthStore((state) => state.setUser);
  const setStatus = useAuthStore((state) => state.setStatus);
  const clear = useAuthStore((state) => state.clear);

  useEffect(() => {
    let cancelled = false;

    async function boot() {
      if (!token) {
        setStatus("ready");
        return;
      }
      setStatus("loading");
      try {
        const user = await fetchMe();
        if (!cancelled) {
          setUser(user);
        }
      } catch {
        if (!cancelled) {
          clear();
        }
      }
    }

    void boot();
    return () => {
      cancelled = true;
    };
  }, [token, setUser, setStatus, clear]);

  return children;
}
