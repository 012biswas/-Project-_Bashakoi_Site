import { create } from "zustand";

export type AuthUser = {
  id: string;
  role: string;
  full_name: string;
  email?: string | null;
  capabilities: string[];
};

type AuthStatus = "idle" | "loading" | "ready";

type AuthState = {
  /** Access token lives in memory only; the httpOnly refresh cookie restores it on reload. */
  token: string | null;
  user: AuthUser | null;
  status: AuthStatus;
  /** True while the signed-in user has not accepted the current EULA. */
  eulaRequired: boolean;
  /** Set when the server reports the account is suspended/blacklisted. */
  blocked: boolean;
  setSession: (token: string, user: AuthUser) => void;
  setToken: (token: string) => void;
  setUser: (user: AuthUser) => void;
  setStatus: (status: AuthStatus) => void;
  setEulaRequired: (value: boolean) => void;
  setBlocked: (value: boolean) => void;
  clear: () => void;
};

export const useAuthStore = create<AuthState>()((set) => ({
  token: null,
  user: null,
  status: "idle",
  eulaRequired: false,
  blocked: false,
  setSession: (token, user) => set({ token, user, status: "ready", blocked: false }),
  setToken: (token) => set({ token }),
  setUser: (user) => set({ user, status: "ready" }),
  setStatus: (status) => set({ status }),
  setEulaRequired: (eulaRequired) => set({ eulaRequired }),
  setBlocked: (blocked) => set({ blocked }),
  clear: () => set({ token: null, user: null, status: "ready", eulaRequired: false }),
}));
