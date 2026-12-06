import { create } from "zustand";
import { persist } from "zustand/middleware";

export type AuthUser = {
  id: string;
  role: string;
  full_name: string;
  email: string | null;
  capabilities: string[];
};

type AuthStatus = "idle" | "loading" | "ready";

type AuthState = {
  token: string | null;
  user: AuthUser | null;
  status: AuthStatus;
  setSession: (token: string, user: AuthUser) => void;
  setUser: (user: AuthUser) => void;
  setStatus: (status: AuthStatus) => void;
  clear: () => void;
};

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      token: null,
      user: null,
      status: "idle",
      setSession: (token, user) => set({ token, user, status: "ready" }),
      setUser: (user) => set({ user, status: "ready" }),
      setStatus: (status) => set({ status }),
      clear: () => set({ token: null, user: null, status: "ready" }),
    }),
    {
      name: "bashakoi-auth",
      partialize: (state) => ({ token: state.token, user: state.user }),
    },
  ),
);
