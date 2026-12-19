import { useMutation, useQuery } from "@tanstack/react-query";

import {
  acceptEula,
  currentEula,
  login,
  logout,
  signup,
  verifyMfa,
  type AuthResponse,
} from "@/features/auth/api";
import { useAuthStore } from "@/shared/stores/authStore";

/** Store a session if the response carries one; returns true when signed in. */
export function applyAuthResponse(res: AuthResponse): boolean {
  if (res.access_token && res.user) {
    useAuthStore.getState().setSession(res.access_token, res.user);
    return true;
  }
  return false;
}

export function useLogin() {
  return useMutation({ mutationFn: login });
}

export function useSignup() {
  return useMutation({ mutationFn: signup });
}

export function useVerifyMfa() {
  return useMutation({
    mutationFn: ({ challengeId, code }: { challengeId: string; code: string }) =>
      verifyMfa(challengeId, code),
  });
}

export function useLogout() {
  return useMutation({
    mutationFn: logout,
    onSettled: () => useAuthStore.getState().clear(),
  });
}

export function useEula() {
  return useQuery({ queryKey: ["eula"], queryFn: currentEula });
}

export function useAcceptEula() {
  return useMutation({
    mutationFn: acceptEula,
    onSuccess: () => useAuthStore.getState().setEulaRequired(false),
  });
}
