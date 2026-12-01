# Database notes

Schema source: `backend/db/000_schema.sql` (copied from the course-supplied `schema.sql`, unmodified).

Additive migrations live in `backend/db/migrations/` (`001_….sql`, …).

## Normalization / ER

TODO (I12): document normalization justification and ER diagram.

## Gaps handled by migrations / app code

See backend PLAN §6 — upcoming listings view, area boundaries via seed, landmark precompute, etc.
