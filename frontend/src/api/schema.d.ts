/**
 * GENERATED — run `pnpm gen:api` once the backend serves /openapi.json.
 * Minimal placeholder so the client compiles before generation.
 */
export interface paths {
  "/health": {
    get: {
      responses: {
        200: {
          content: {
            "application/json": { status: string };
          };
        };
      };
    };
  };
}

export interface components {
  schemas: Record<string, never>;
}

export type operations = Record<string, never>;
