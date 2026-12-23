import { client } from "@/api/client";
import { ApiError, toApiError, unwrap } from "@/api/unwrap";
import type { components } from "@/api/schema";

export type AuthUser = components["schemas"]["AuthUser"];
export type AuthResponse = components["schemas"]["AuthResponse"];
export type Me = components["schemas"]["MeResponse"];
export type Eula = components["schemas"]["EulaCurrent"];

export { ApiError, toApiError, unwrap };

export async function signup(body: components["schemas"]["SignupRequest"]): Promise<AuthResponse> {
  return unwrap(await client.POST("/auth/signup", { body }));
}

/** Returns `mfa_required` + `challenge_id` instead of a session when 2FA is on. */
export async function login(body: components["schemas"]["LoginRequest"]): Promise<AuthResponse> {
  return unwrap(await client.POST("/auth/login", { body }));
}

export async function verifyMfa(challengeId: string, code: string): Promise<AuthResponse> {
  return unwrap(
    await client.POST("/auth/mfa/verify", { body: { challenge_id: challengeId, code } }),
  );
}

export async function logout(): Promise<void> {
  await client.POST("/auth/logout");
}

export async function fetchMe(): Promise<Me> {
  return unwrap(await client.GET("/me"));
}

export async function currentEula(): Promise<Eula> {
  return unwrap(await client.GET("/eula/current"));
}

export async function acceptEula(version: string): Promise<void> {
  unwrap(await client.POST("/eula/accept", { body: { version } }));
}
