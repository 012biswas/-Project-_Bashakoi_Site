/**
 * Hand-written stand-in until `pnpm gen:api` overwrites this from /openapi.json.
 * Paths are relative to the client base `/api/v1`.
 */

export interface components {
  schemas: {
    AuthUser: {
      id: string;
      role: string;
      full_name: string;
      email: string | null;
      capabilities: string[];
    };
    AuthResponse: {
      access_token: string;
      token_type: string;
      user: components["schemas"]["AuthUser"];
    };
    SignupRequest: {
      email: string;
      password: string;
      full_name: string;
      role: "tenant" | "host";
    };
    LoginRequest: {
      email: string;
      password: string;
    };
    ListingCard: {
      listing_id: string;
      title: string;
      monthly_rent: number;
      property_type: string | null;
      bedrooms: number | null;
      bathrooms: number | null;
      area_name: string | null;
      host_rating: number | null;
    };
    ListingPage: {
      items: components["schemas"]["ListingCard"][];
      total: number;
      page: number;
      page_size: number;
    };
    ErrorBody: {
      error: {
        code: string;
        message: string;
        fields?: Record<string, string>;
      };
    };
  };
}

export interface paths {
  "/auth/signup": {
    post: {
      requestBody: {
        content: {
          "application/json": components["schemas"]["SignupRequest"];
        };
      };
      responses: {
        200: {
          content: {
            "application/json": components["schemas"]["AuthResponse"];
          };
        };
        422: {
          content: {
            "application/json": components["schemas"]["ErrorBody"];
          };
        };
      };
    };
  };
  "/auth/login": {
    post: {
      requestBody: {
        content: {
          "application/json": components["schemas"]["LoginRequest"];
        };
      };
      responses: {
        200: {
          content: {
            "application/json": components["schemas"]["AuthResponse"];
          };
        };
        401: {
          content: {
            "application/json": components["schemas"]["ErrorBody"];
          };
        };
      };
    };
  };
  "/me": {
    get: {
      responses: {
        200: {
          content: {
            "application/json": components["schemas"]["AuthUser"];
          };
        };
        401: {
          content: {
            "application/json": components["schemas"]["ErrorBody"];
          };
        };
      };
    };
  };
  "/browse/listings": {
    get: {
      parameters: {
        query?: {
          page?: number;
          page_size?: number;
        };
      };
      responses: {
        200: {
          content: {
            "application/json": components["schemas"]["ListingPage"];
          };
        };
      };
    };
  };
}

export type operations = Record<string, never>;
