export class ApiError extends Error {
  fields?: Record<string, string>;
  code?: string;

  constructor(message: string, opts: { fields?: Record<string, string>; code?: string } = {}) {
    super(message);
    this.name = "ApiError";
    this.fields = opts.fields;
    this.code = opts.code;
  }
}

export function toApiError(error: unknown): ApiError {
  if (error && typeof error === "object" && "error" in error) {
    const body = (
      error as { error?: { message?: string; code?: string; fields?: Record<string, string> } }
    ).error;
    if (body?.message) {
      return new ApiError(body.message, { fields: body.fields, code: body.code });
    }
  }
  return new ApiError("Request failed");
}

/** Unwrap an openapi-fetch result, or throw an ApiError carrying the server's code/fields. */
export function unwrap<T>(result: { data?: T; error?: unknown; response?: Response }): T {
  if (result.data !== undefined) return result.data;
  if (result.response?.status === 204 || (result.response?.ok && result.error === undefined)) {
    return undefined as T;
  }
  throw toApiError(result.error);
}
