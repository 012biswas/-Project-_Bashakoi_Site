/**
 * openapi-react-query client. Full wiring in I0/I1 after `pnpm gen:api`.
 * Until then, feature code can use TanStack Query + `client` directly.
 */
import { client } from "@/api/client";

export const $api = {
  client,
  // Placeholder shape: $api.useQuery("get", "/me") after openapi-react-query setup
};
