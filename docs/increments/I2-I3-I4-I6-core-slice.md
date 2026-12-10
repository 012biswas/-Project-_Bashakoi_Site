# I2 / I3 / I4 / I6 — Core Slice

## Goal

Add profile editing, general settings (including a white/black theme toggle), host listing creation with Supabase Storage photo upload, basic-filtered browse + listing detail, and polling-based inquiries and chat.

## Endpoints Added

- **Users (I2):** `GET/PATCH /api/v1/me/profile`, `GET/PATCH /api/v1/me/settings`
- **Listings (I3):** `GET /api/v1/meta/reference`, `GET /api/v1/me/listings`, `POST /api/v1/listings`, `POST /api/v1/listings/{listing_id}/state`, `POST /api/v1/listings/{listing_id}/media`
- **Browse (I4):** `GET /api/v1/browse/listings` (with `area_id`, `rent_min`, `rent_max`, `bedrooms_min`, `type_code`), `GET /api/v1/browse/listings/{listing_id}`
- **Chat (I6):** `POST /api/v1/listings/{listing_id}/inquiries`, `GET /api/v1/me/inquiries`, `POST /api/v1/inquiries/{inquiry_id}/respond`, `GET /api/v1/me/conversations`, `GET/POST /api/v1/conversations/{conversation_id}/messages`

## Supabase Storage Prerequisite

Create a bucket named `listing-media` in your Supabase project for listing photo uploads.

## Deviations & Deferred Items

- **Chat transport & encryption:** Uses 3-second polling instead of WebSockets, and stores UTF-8 plaintext bytes in `chat_messages.ciphertext` (`nonce = b""`, `key_version = 0`) until AES-GCM is wired in a later pass.
- **Theme:** `tokens.css` uses pure white/black for `light`/`dark` so theme switching is easy to test before final styling.
- **Browse:** Basic filters only (no saved searches, favorites, or map yet).
