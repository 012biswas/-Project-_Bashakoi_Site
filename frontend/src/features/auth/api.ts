import { client } from "@/api/client";
import type { components } from "@/api/schema";

export type AuthUser = components["schemas"]["AuthUser"];
export type AuthResponse = components["schemas"]["AuthResponse"];

export class ApiError extends Error {
  fields?: Record<string, string>;

  constructor(message: string, fields?: Record<string, string>) {
    super(message);
    this.name = "ApiError";
    this.fields = fields;
  }
}

function toApiError(error: unknown): ApiError {
  if (error && typeof error === "object" && "error" in error) {
    const body = (error as { error?: { message?: string; fields?: Record<string, string> } }).error;
    if (body?.message) {
      return new ApiError(body.message, body.fields);
    }
  }
  return new ApiError("Request failed");
}

export async function signup(body: components["schemas"]["SignupRequest"]): Promise<AuthResponse> {
  const { data, error } = await client.POST("/auth/signup", { body });
  if (!data) {
    throw toApiError(error);
  }
  return data;
}

export async function login(body: components["schemas"]["LoginRequest"]): Promise<AuthResponse> {
  const { data, error } = await client.POST("/auth/login", { body });
  if (!data) {
    throw toApiError(error);
  }
  return data;
}

export async function fetchMe(): Promise<AuthUser> {
  const { data, error } = await client.GET("/me");
  if (!data) {
    throw toApiError(error);
  }
  return data;
}
