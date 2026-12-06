import { useAuthStore } from "@/shared/stores/authStore";

/** True when the signed-in user's capabilities include `cap`. */
export function useCan(cap: string): boolean {
  const capabilities = useAuthStore((state) => state.user?.capabilities);
  return capabilities?.includes(cap) ?? false;
}
