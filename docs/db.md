# Database notes

Schema source: `backend/db/000_schema.sql` (copied from the course-supplied `schema.sql`, unmodified).

Additive migrations live in `backend/db/migrations/` (`001_….sql`, …).

## Normalization / ER

TODO (I12): document normalization justification and ER diagram.

## Gaps handled by migrations / app code

See backend PLAN §6. Applied so far:

- `migrations/001_v_upcoming_listings.sql`: view of upcoming listings for `source=upcoming`.
- Area centroids and EULA v1 come from `scripts/seed_reference.py`.
- Triggers own listing-state exclusivity, rating weight and reputation, and chat `message_count`; the app never updates those by hand.
- Chat rows with `key_version = 0` are legacy plaintext and stay readable; new rows are AES-GCM.
