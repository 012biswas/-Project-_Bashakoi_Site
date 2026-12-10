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
    ProfileResponse: {
      id: string;
      role: string;
      full_name: string;
      display_name: string | null;
      phone: string | null;
      bio: string | null;
      gender: "male" | "female" | "other" | "undisclosed" | null;
      occupation: "student" | "working_professional" | "other" | null;
      household_type: "bachelor" | "family" | "couple" | null;
      household_size: number | null;
      has_children: boolean | null;
      has_pets: boolean | null;
      smokes: boolean | null;
      provider_type: "owner" | "manager" | "authorized_representative" | null;
    };
    ProfileUpdate: Partial<Omit<components["schemas"]["ProfileResponse"], "id" | "role">>;
    SettingsResponse: {
      theme: "light" | "dark" | "device";
      language: "en" | "bn";
      email_notifications: boolean;
      push_notifications: boolean;
    };
    SettingsUpdate: Partial<components["schemas"]["SettingsResponse"]>;
    ReferenceData: {
      areas: { area_id: number; name: string }[];
      property_types: { type_id: number; code: string; name: string }[];
    };
    ListingCreate: {
      title: string;
      description?: string | null;
      monthly_rent: number;
      type_id: number;
      area_id?: number | null;
      address_line: string;
      bedrooms: number;
      bathrooms: number;
      size_sqft?: number | null;
    };
    HostListingItem: {
      listing_id: string;
      property_id: string;
      title: string;
      monthly_rent: number;
      state: "draft" | "available" | "upcoming" | "occupied";
      area_name: string | null;
      property_type: string | null;
      bedrooms: number | null;
      bathrooms: number | null;
      cover_url: string | null;
    };
    HostListingDetail: components["schemas"]["HostListingItem"] & {
      description: string | null;
      type_id: number;
      area_id: number | null;
      address_line: string;
      size_sqft: number | null;
      media: string[];
    };
    ListingUpdate: Partial<components["schemas"]["ListingCreate"]>;
    ListingCard: {
      listing_id: string;
      title: string;
      monthly_rent: number;
      property_type: string | null;
      bedrooms: number | null;
      bathrooms: number | null;
      area_name: string | null;
      host_name: string | null;
      host_rating: number | null;
      cover_url: string | null;
    };
    ListingDetail: components["schemas"]["ListingCard"] & {
      description: string | null;
      address_line: string | null;
      size_sqft: number | null;
      host_id: string | null;
      media: string[];
    };
    ListingPage: {
      items: components["schemas"]["ListingCard"][];
      total: number;
      page: number;
      page_size: number;
    };
    InquiryItem: {
      inquiry_id: string;
      listing_id: string;
      listing_title: string;
      tenant_id: string;
      tenant_name: string;
      host_id: string;
      host_name: string;
      message: string;
      status: string;
      host_response: string | null;
      conversation_id: string | null;
      created_at: string;
    };
    InquiryCreatedResponse: {
      inquiry_id: string;
      conversation_id: string;
    };
    ConversationItem: {
      conversation_id: string;
      listing_id: string | null;
      listing_title: string | null;
      counterparty_id: string;
      counterparty_name: string;
      message_count: number;
      last_message_at: string | null;
    };
    MessageItem: {
      message_id: number;
      conversation_id: string;
      sender_id: string;
      body: string;
      sent_at: string;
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
      requestBody: { content: { "application/json": components["schemas"]["SignupRequest"] } };
      responses: {
        200: { content: { "application/json": components["schemas"]["AuthResponse"] } };
        422: { content: { "application/json": components["schemas"]["ErrorBody"] } };
      };
    };
  };
  "/auth/login": {
    post: {
      requestBody: { content: { "application/json": components["schemas"]["LoginRequest"] } };
      responses: {
        200: { content: { "application/json": components["schemas"]["AuthResponse"] } };
        401: { content: { "application/json": components["schemas"]["ErrorBody"] } };
      };
    };
  };
  "/me": {
    get: {
      responses: {
        200: { content: { "application/json": components["schemas"]["AuthUser"] } };
        401: { content: { "application/json": components["schemas"]["ErrorBody"] } };
      };
    };
  };
  "/me/profile": {
    get: {
      responses: {
        200: { content: { "application/json": components["schemas"]["ProfileResponse"] } };
      };
    };
    patch: {
      requestBody: { content: { "application/json": components["schemas"]["ProfileUpdate"] } };
      responses: {
        200: { content: { "application/json": components["schemas"]["ProfileResponse"] } };
      };
    };
  };
  "/me/settings": {
    get: {
      responses: {
        200: { content: { "application/json": components["schemas"]["SettingsResponse"] } };
      };
    };
    patch: {
      requestBody: { content: { "application/json": components["schemas"]["SettingsUpdate"] } };
      responses: {
        200: { content: { "application/json": components["schemas"]["SettingsResponse"] } };
      };
    };
  };
  "/meta/reference": {
    get: {
      responses: {
        200: { content: { "application/json": components["schemas"]["ReferenceData"] } };
      };
    };
  };
  "/me/listings": {
    get: {
      responses: {
        200: { content: { "application/json": components["schemas"]["HostListingItem"][] } };
      };
    };
  };
  "/listings": {
    post: {
      requestBody: { content: { "application/json": components["schemas"]["ListingCreate"] } };
      responses: {
        200: { content: { "application/json": components["schemas"]["HostListingItem"] } };
      };
    };
  };
  "/listings/{listing_id}": {
    get: {
      parameters: { path: { listing_id: string } };
      responses: {
        200: { content: { "application/json": components["schemas"]["HostListingDetail"] } };
      };
    };
    patch: {
      parameters: { path: { listing_id: string } };
      requestBody: { content: { "application/json": components["schemas"]["ListingUpdate"] } };
      responses: {
        200: { content: { "application/json": components["schemas"]["HostListingDetail"] } };
      };
    };
  };
  "/listings/{listing_id}/state": {
    post: {
      parameters: { path: { listing_id: string } };
      requestBody: {
        content: {
          "application/json": {
            to: "available" | "upcoming" | "occupied";
            expected_available_date?: string | null;
          };
        };
      };
      responses: {
        200: { content: { "application/json": Record<string, string> } };
      };
    };
  };
  "/browse/listings": {
    get: {
      parameters: {
        query?: {
          page?: number;
          page_size?: number;
          area_id?: number;
          rent_min?: number;
          rent_max?: number;
          bedrooms_min?: number;
          type_code?: string;
        };
      };
      responses: {
        200: { content: { "application/json": components["schemas"]["ListingPage"] } };
      };
    };
  };
  "/browse/listings/{listing_id}": {
    get: {
      parameters: { path: { listing_id: string } };
      responses: {
        200: { content: { "application/json": components["schemas"]["ListingDetail"] } };
      };
    };
  };
  "/listings/{listing_id}/inquiries": {
    post: {
      parameters: { path: { listing_id: string } };
      requestBody: { content: { "application/json": { message: string } } };
      responses: {
        200: { content: { "application/json": components["schemas"]["InquiryCreatedResponse"] } };
      };
    };
  };
  "/me/inquiries": {
    get: {
      responses: {
        200: { content: { "application/json": components["schemas"]["InquiryItem"][] } };
      };
    };
  };
  "/inquiries/{inquiry_id}/respond": {
    post: {
      parameters: { path: { inquiry_id: string } };
      requestBody: {
        content: {
          "application/json": {
            status: "responded" | "declined";
            host_response?: string | null;
          };
        };
      };
      responses: {
        200: { content: { "application/json": Record<string, string> } };
      };
    };
  };
  "/me/conversations": {
    get: {
      responses: {
        200: { content: { "application/json": components["schemas"]["ConversationItem"][] } };
      };
    };
  };
  "/conversations/{conversation_id}/messages": {
    get: {
      parameters: { path: { conversation_id: string } };
      responses: {
        200: { content: { "application/json": components["schemas"]["MessageItem"][] } };
      };
    };
    post: {
      parameters: { path: { conversation_id: string } };
      requestBody: { content: { "application/json": { body: string } } };
      responses: {
        200: { content: { "application/json": components["schemas"]["MessageItem"] } };
      };
    };
  };
}

export type operations = Record<string, never>;
