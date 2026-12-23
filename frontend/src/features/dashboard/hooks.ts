import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { client } from "@/api/client";
import type { components } from "@/api/schema";
import { unwrap } from "@/api/unwrap";


export type Preferences = components["schemas"]["PreferencesPayload"];

export const meKeys = {
  profile: ["me", "profile"] as const,
  settings: ["me", "settings"] as const,
  preferences: ["me", "preferences"] as const,
  blocks: ["me", "blocks"] as const,
  dashboard: ["me", "dashboard"] as const,
};

export const useProfile = () => useQuery({ queryKey: meKeys.profile, queryFn: async () => unwrap(await client.GET("/me/profile")) });
export const useSettings = () => useQuery({ queryKey: meKeys.settings, queryFn: async () => unwrap(await client.GET("/me/settings")) });
export const usePreferences = () => useQuery({ queryKey: meKeys.preferences, queryFn: async () => unwrap(await client.GET("/me/preferences")) });
export const useDashboard = () => useQuery({ queryKey: meKeys.dashboard, queryFn: async () => unwrap(await client.GET("/me/dashboard")) });
export const useBlocks = () => useQuery({ queryKey: meKeys.blocks, queryFn: async () => unwrap(await client.GET("/me/blocks")) });
export const usePublicProfile = (userId: string | undefined) =>
  useQuery({
    queryKey: ["users", userId],
    enabled: !!userId,
    queryFn: async () => unwrap(await client.GET("/users/{user_id}", { params: { path: { user_id: userId! } } })),
  });

function useSave<T>(key: readonly string[], fn: (body: T) => Promise<unknown>) {
  const qc = useQueryClient();
  return useMutation({ mutationFn: fn, onSuccess: () => qc.invalidateQueries({ queryKey: key }) });
}

export const useUpdateProfile = () =>
  useSave(meKeys.profile, async (body: components["schemas"]["ProfileUpdate"]) => unwrap(await client.PATCH("/me/profile", { body })));
export const useUpdateSettings = () =>
  useSave(meKeys.settings, async (body: components["schemas"]["SettingsUpdate"]) => unwrap(await client.PATCH("/me/settings", { body })));
export const useSavePreferences = () =>
  useSave(meKeys.preferences, async (body: Preferences) => unwrap(await client.PUT("/me/preferences", { body })));
export const useBlockUser = () =>
  useSave(meKeys.blocks, async (userId: string) => unwrap(await client.POST("/me/blocks", { body: { user_id: userId } })));
export const useUnblockUser = () =>
  useSave(meKeys.blocks, async (userId: string) => unwrap(await client.DELETE("/me/blocks/{user_id}", { params: { path: { user_id: userId } } })));

