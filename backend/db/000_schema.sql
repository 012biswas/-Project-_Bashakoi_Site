-- =====================================================================
--  BashaKoi — Database Schema
--  CSE 4113 Internet Programming Lab
--  Target: Supabase (PostgreSQL 15+, PostGIS, pg_trgm, pg_cron optional)
--
--  Run in the Supabase SQL editor (search_path already includes
--  "extensions"). Sections:
--    0. Extensions & enums
--    1. Reference / geography tables
--    2. Users, tenants, hosts, preferences
--    3. Properties
--    4. Listings (core + one relation per availability state, booking, tenancy)
--    5. Communication (inquiries, 30-day encrypted chat)
--    6. Ratings & reputation
--    7. Tenant engagement (favorites, saved searches, comparison, ...)
--    8. Moderation, reports, audit
--    9. ML / analytics
--   10. Functions & triggers
--   11. Views
--   12. Indexes
--   13. Seed data
--   14. Row Level Security (defense-in-depth; FastAPI is the primary gate)
--   15. Scheduled jobs
-- =====================================================================


-- =====================================================================
-- 0. EXTENSIONS & ENUMS
-- =====================================================================
CREATE SCHEMA IF NOT EXISTS extensions;
CREATE EXTENSION IF NOT EXISTS postgis  WITH SCHEMA extensions;
CREATE EXTENSION IF NOT EXISTS pg_trgm  WITH SCHEMA extensions;

-- users / identity
CREATE TYPE user_role        AS ENUM ('tenant', 'host', 'admin');
CREATE TYPE account_status   AS ENUM ('active', 'warned', 'suspended', 'blacklisted', 'removed');
CREATE TYPE gender_type      AS ENUM ('male', 'female', 'other', 'undisclosed');
CREATE TYPE occupation_type  AS ENUM ('student', 'working_professional', 'other');
CREATE TYPE household_type   AS ENUM ('bachelor', 'family', 'couple');
CREATE TYPE provider_type    AS ENUM ('owner', 'manager', 'authorized_representative');
CREATE TYPE theme_mode       AS ENUM ('light', 'dark', 'device');

-- property
CREATE TYPE furnishing_type  AS ENUM ('unfurnished', 'semi_furnished', 'furnished');
CREATE TYPE facing_direction AS ENUM ('north', 'south', 'east', 'west',
                                      'north_east', 'north_west', 'south_east', 'south_west');
CREATE TYPE gas_supply_type  AS ENUM ('pipeline', 'cylinder', 'none');
CREATE TYPE area_level       AS ENUM ('division', 'district', 'thana', 'neighborhood');
CREATE TYPE landmark_type    AS ENUM ('university', 'school', 'hospital', 'mosque', 'market',
                                      'mall', 'metro_station', 'bus_stop', 'park', 'other');

-- listing
CREATE TYPE listing_state       AS ENUM ('available', 'upcoming', 'occupied');
CREATE TYPE verification_status AS ENUM ('unverified', 'pending', 'verified', 'rejected');
CREATE TYPE freshness_status    AS ENUM ('active', 'possibly_outdated', 'expired');
CREATE TYPE source_type         AS ENUM ('provider_submitted', 'newspaper', 'signboard',
                                         'website', 'social_media', 'other');
CREATE TYPE collection_method   AS ENUM ('provider_upload', 'manual', 'scraping', 'ocr', 'api_import');
CREATE TYPE gender_policy       AS ENUM ('any', 'male_only', 'female_only');
CREATE TYPE listing_event_type  AS ENUM ('view', 'save', 'unsave', 'contact', 'compare', 'map_click', 'bounce');

-- interactions
CREATE TYPE inquiry_status   AS ENUM ('pending', 'responded', 'declined', 'closed');
CREATE TYPE booking_status   AS ENUM ('held', 'confirmed', 'cancelled', 'expired', 'completed');
CREATE TYPE tenancy_status   AS ENUM ('active', 'ended', 'terminated');
CREATE TYPE interaction_level AS ENUM ('chat_only', 'booked', 'handed_over', 'settled_tenant');

-- moderation / system
CREATE TYPE report_type      AS ENUM ('incorrect_info', 'fake_listing', 'unavailable', 'misleading',
                                      'false_tenant_claim', 'abusive_behavior', 'other');
CREATE TYPE report_status    AS ENUM ('open', 'under_review', 'escalated', 'resolved', 'dismissed');
CREATE TYPE moderation_action_type AS ENUM ('warning', 'suspension', 'blacklist', 'removal', 'restoration');
CREATE TYPE review_status    AS ENUM ('pending', 'approved', 'rejected');
CREATE TYPE notification_type AS ENUM ('saved_search_match', 'inquiry_received', 'inquiry_response',
                                       'new_message', 'booking_update', 'rating_received',
                                       'moderation', 'system');

-- ML
CREATE TYPE ml_model_kind    AS ENUM ('recommender', 'rent_regression', 'decision_tree', 'svm', 'clustering');
CREATE TYPE price_assessment AS ENUM ('underpriced', 'fair', 'overpriced');


-- =====================================================================
-- 1. REFERENCE / GEOGRAPHY TABLES
-- =====================================================================

-- Hierarchical areas (district > thana > neighborhood). Boundary polygons let
-- the map support "select an area" searches and area-level analytics.
CREATE TABLE areas (
  area_id        integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name           text        NOT NULL,
  name_bn        text,
  level          area_level  NOT NULL DEFAULT 'neighborhood',
  parent_area_id integer     REFERENCES areas(area_id),
  boundary       geometry(MultiPolygon, 4326),
  centroid       geography(Point, 4326),
  created_at     timestamptz NOT NULL DEFAULT now(),
  UNIQUE NULLS NOT DISTINCT (name, parent_area_id)
);

CREATE TABLE landmarks (
  landmark_id    integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name           text          NOT NULL,
  name_bn        text,
  landmark_type  landmark_type NOT NULL DEFAULT 'other',
  location       geography(Point, 4326) NOT NULL,
  area_id        integer       REFERENCES areas(area_id),
  created_at     timestamptz   NOT NULL DEFAULT now()
);

CREATE TABLE property_types (               -- flat, house, room, sublet, hostel/mess, ...
  type_id   smallint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  code      text NOT NULL UNIQUE,
  name      text NOT NULL,
  name_bn   text
);

CREATE TABLE amenities (                    -- lift, generator, parking, security, ...
  amenity_id smallint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  code       text NOT NULL UNIQUE,
  name       text NOT NULL,
  name_bn    text,
  category   text                           -- e.g. 'utility', 'security', 'comfort'
);

CREATE TABLE eula_versions (
  version        text PRIMARY KEY,
  effective_from timestamptz NOT NULL,
  document_url   text NOT NULL
);


-- =====================================================================
-- 2. USERS, TENANTS, HOSTS, PREFERENCES
-- =====================================================================

-- One row per Supabase auth user. Authentication, passwords and 2FA/MFA
-- factors live in Supabase Auth (auth.*) and are intentionally not duplicated.
CREATE TABLE users (
  id             uuid PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  role           user_role      NOT NULL,
  full_name      text           NOT NULL,
  display_name   text,
  phone          text UNIQUE,
  avatar_url     text,
  bio            text,
  account_status account_status NOT NULL DEFAULT 'active',
  created_at     timestamptz    NOT NULL DEFAULT now(),
  updated_at     timestamptz    NOT NULL DEFAULT now(),
  CONSTRAINT chk_users_phone_bd CHECK (phone IS NULL OR phone ~ '^(\+?88)?01[3-9][0-9]{8}$')
);

CREATE TABLE user_settings (
  user_id              uuid PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  theme                theme_mode NOT NULL DEFAULT 'device',     -- light / dark / device
  language             text       NOT NULL DEFAULT 'en' CHECK (language IN ('en', 'bn')),
  email_notifications  boolean    NOT NULL DEFAULT true,
  push_notifications   boolean    NOT NULL DEFAULT true,
  updated_at           timestamptz NOT NULL DEFAULT now()
);

-- Tenant subtype. Attributes here are matched against listing restrictions.
CREATE TABLE tenants (
  user_id        uuid PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  gender         gender_type     NOT NULL DEFAULT 'undisclosed',
  occupation     occupation_type,
  household_type household_type,
  household_size smallint CHECK (household_size > 0),
  has_children   boolean NOT NULL DEFAULT false,
  has_pets       boolean NOT NULL DEFAULT false,
  smokes         boolean NOT NULL DEFAULT false,
  created_at     timestamptz NOT NULL DEFAULT now(),
  updated_at     timestamptz NOT NULL DEFAULT now()
);

-- Host ("Property Provider") subtype.
-- NID verification: only the OUTCOME is stored. No NID number, image or hash
-- is retained after review (NFR-06).
CREATE TABLE hosts (
  user_id             uuid PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  provider_type       provider_type       NOT NULL DEFAULT 'owner',
  verification_status verification_status NOT NULL DEFAULT 'unverified',
  verified_at         timestamptz,
  created_at          timestamptz NOT NULL DEFAULT now(),
  updated_at          timestamptz NOT NULL DEFAULT now()
);

-- Tenant's rental preferences (feeds search defaults and recommendations).
CREATE TABLE tenant_preferences (
  tenant_id            uuid PRIMARY KEY REFERENCES tenants(user_id) ON DELETE CASCADE,
  budget_min           numeric(12,2) CHECK (budget_min >= 0),
  budget_max           numeric(12,2) CHECK (budget_max >= 0),
  min_bedrooms         smallint      CHECK (min_bedrooms >= 0),
  min_bathrooms        smallint      CHECK (min_bathrooms >= 0),
  min_size_sqft        integer       CHECK (min_size_sqft > 0),
  max_size_sqft        integer       CHECK (max_size_sqft > 0),
  furnishing           furnishing_type,                 -- NULL = no preference
  requires_rent_freeze boolean       NOT NULL DEFAULT false,
  min_host_reputation  numeric(3,2)  CHECK (min_host_reputation BETWEEN 1 AND 5),
  updated_at           timestamptz   NOT NULL DEFAULT now(),
  CONSTRAINT chk_pref_budget CHECK (budget_min IS NULL OR budget_max IS NULL OR budget_min <= budget_max),
  CONSTRAINT chk_pref_size   CHECK (min_size_sqft IS NULL OR max_size_sqft IS NULL OR min_size_sqft <= max_size_sqft)
);

CREATE TABLE tenant_preferred_areas (
  tenant_id uuid    NOT NULL REFERENCES tenants(user_id) ON DELETE CASCADE,
  area_id   integer NOT NULL REFERENCES areas(area_id),
  PRIMARY KEY (tenant_id, area_id)
);
CREATE TABLE tenant_preferred_property_types (
  tenant_id uuid     NOT NULL REFERENCES tenants(user_id) ON DELETE CASCADE,
  type_id   smallint NOT NULL REFERENCES property_types(type_id),
  PRIMARY KEY (tenant_id, type_id)
);
CREATE TABLE tenant_preferred_amenities (
  tenant_id  uuid     NOT NULL REFERENCES tenants(user_id) ON DELETE CASCADE,
  amenity_id smallint NOT NULL REFERENCES amenities(amenity_id),
  PRIMARY KEY (tenant_id, amenity_id)
);

-- Host's default tenant criteria (Host Dashboard -> "set preferences").
-- Copied into listing_restrictions when a new listing is created.
CREATE TABLE host_tenant_preferences (
  host_id               uuid PRIMARY KEY REFERENCES hosts(user_id) ON DELETE CASCADE,
  gender_policy         gender_policy NOT NULL DEFAULT 'any',
  family_allowed        boolean NOT NULL DEFAULT true,
  bachelor_allowed      boolean NOT NULL DEFAULT true,
  couples_allowed       boolean NOT NULL DEFAULT true,
  students_allowed      boolean NOT NULL DEFAULT true,
  professionals_allowed boolean NOT NULL DEFAULT true,
  pets_allowed          boolean NOT NULL DEFAULT false,
  children_allowed      boolean NOT NULL DEFAULT true,
  smoking_allowed       boolean NOT NULL DEFAULT false,
  rent_freeze_allowed   boolean NOT NULL DEFAULT false,
  min_tenant_reputation numeric(3,2) CHECK (min_tenant_reputation BETWEEN 1 AND 5),
  updated_at            timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE user_blocks (
  blocker_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  blocked_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (blocker_id, blocked_id),
  CHECK (blocker_id <> blocked_id)
);

CREATE TABLE eula_acceptances (
  user_id     uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  version     text NOT NULL REFERENCES eula_versions(version),
  accepted_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (user_id, version)
);

-- NID verification workflow. Deliberately holds NO personal document data.
CREATE TABLE verification_requests (
  request_id    uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  host_id       uuid NOT NULL REFERENCES hosts(user_id) ON DELETE CASCADE,
  status        review_status NOT NULL DEFAULT 'pending',
  submitted_at  timestamptz NOT NULL DEFAULT now(),
  reviewed_by   uuid REFERENCES users(id),
  reviewed_at   timestamptz,
  reviewer_note text
);


-- =====================================================================
-- 3. PROPERTIES  (the physical unit; one property can have many listings
--                  over time)
-- =====================================================================

CREATE TABLE data_collection_batches (
  batch_id           integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  source_name        text              NOT NULL,           -- e.g. newspaper / site name
  collection_method  collection_method NOT NULL,
  collected_at       timestamptz       NOT NULL DEFAULT now(),
  listings_collected integer           NOT NULL DEFAULT 0,
  status             text              NOT NULL DEFAULT 'completed',
  notes              text,
  created_at         timestamptz       NOT NULL DEFAULT now()
);

CREATE TABLE properties (
  property_id   uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  host_id       uuid REFERENCES hosts(user_id),            -- NULL = unclaimed (collected from public source)
  type_id       smallint NOT NULL REFERENCES property_types(type_id),
  area_id       integer  REFERENCES areas(area_id),
  address_line  text     NOT NULL,
  location      geography(Point, 4326) NOT NULL,
  size_sqft     integer  CHECK (size_sqft > 0),
  bedrooms      smallint NOT NULL CHECK (bedrooms >= 0),
  bathrooms     smallint NOT NULL CHECK (bathrooms >= 0),
  balconies     smallint NOT NULL DEFAULT 0 CHECK (balconies >= 0),
  floor_number  smallint,
  total_floors  smallint CHECK (total_floors > 0),
  unit_label    text,
  furnishing    furnishing_type NOT NULL DEFAULT 'unfurnished',
  facing        facing_direction,
  gas_supply    gas_supply_type,
  year_built    smallint CHECK (year_built BETWEEN 1800 AND 2100),
  created_at    timestamptz NOT NULL DEFAULT now(),
  updated_at    timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT chk_floor_within_building
    CHECK (floor_number IS NULL OR total_floors IS NULL OR floor_number <= total_floors)
);

CREATE TABLE property_amenities (
  property_id uuid     NOT NULL REFERENCES properties(property_id) ON DELETE CASCADE,
  amenity_id  smallint NOT NULL REFERENCES amenities(amenity_id),
  PRIMARY KEY (property_id, amenity_id)
);

CREATE TABLE property_media (                -- files live in Supabase Storage
  media_id     uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  property_id  uuid NOT NULL REFERENCES properties(property_id) ON DELETE CASCADE,
  storage_path text NOT NULL,
  caption      text,
  is_cover     boolean NOT NULL DEFAULT false,
  sort_order   integer NOT NULL DEFAULT 0,
  uploaded_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE property_landmarks (            -- "nearby landmarks" with precomputed distance
  property_id uuid    NOT NULL REFERENCES properties(property_id) ON DELETE CASCADE,
  landmark_id integer NOT NULL REFERENCES landmarks(landmark_id) ON DELETE CASCADE,
  distance_m  integer NOT NULL CHECK (distance_m >= 0),
  PRIMARY KEY (property_id, landmark_id)
);


-- =====================================================================
-- 4. LISTINGS
--    "listings" holds everything common to a listing. Availability state is
--    NOT a flag: a listing lives in exactly one of three separate relations
--    (available_listings / upcoming_listings / occupied_listings), kept
--    exclusive by trigger. A listing with no state row is an unpublished
--    draft.
-- =====================================================================

CREATE TABLE listings (
  listing_id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  property_id         uuid NOT NULL REFERENCES properties(property_id),
  title               text NOT NULL,
  description         text,

  -- pricing (BDT)
  monthly_rent        numeric(12,2) NOT NULL CHECK (monthly_rent > 0),
  security_deposit    numeric(12,2) CHECK (security_deposit >= 0),
  service_charge      numeric(12,2) CHECK (service_charge >= 0),
  utilities_included  boolean NOT NULL DEFAULT false,
  rent_negotiable     boolean NOT NULL DEFAULT false,

  -- contact shown for the listing (may differ from account, or be a public ad's number)
  contact_name        text,
  contact_phone       text,
  contact_email       text,

  -- provenance & data quality
  source_type         source_type NOT NULL DEFAULT 'provider_submitted',
  source_url          text,
  source_reference    text,                                 -- e.g. "Prothom Alo, 12 Mar 2026"
  batch_id            integer REFERENCES data_collection_batches(batch_id),
  collected_at        timestamptz NOT NULL DEFAULT now(),
  last_verified_at    timestamptz,
  verification_status verification_status NOT NULL DEFAULT 'unverified',
  freshness_status    freshness_status    NOT NULL DEFAULT 'active',
  expires_at          timestamptz,

  deleted_at          timestamptz,                          -- soft delete (host "remove listing")
  created_at          timestamptz NOT NULL DEFAULT now(),
  updated_at          timestamptz NOT NULL DEFAULT now()
);

-- Tenant restrictions that apply to THIS listing (copied from host defaults).
CREATE TABLE listing_restrictions (
  listing_id            uuid PRIMARY KEY REFERENCES listings(listing_id) ON DELETE CASCADE,
  gender_policy         gender_policy NOT NULL DEFAULT 'any',
  family_allowed        boolean NOT NULL DEFAULT true,
  bachelor_allowed      boolean NOT NULL DEFAULT true,
  couples_allowed       boolean NOT NULL DEFAULT true,
  students_allowed      boolean NOT NULL DEFAULT true,
  professionals_allowed boolean NOT NULL DEFAULT true,
  pets_allowed          boolean NOT NULL DEFAULT false,
  children_allowed      boolean NOT NULL DEFAULT true,
  smoking_allowed       boolean NOT NULL DEFAULT false,
  rent_freeze_allowed   boolean NOT NULL DEFAULT false,
  min_tenant_reputation numeric(3,2) CHECK (min_tenant_reputation BETWEEN 1 AND 5)
);

-- ---- Booking & tenancy (defined before occupied_listings which references tenancies) ----
CREATE TABLE bookings (                       -- temporary hold before handover (FR-06)
  booking_id      uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  listing_id      uuid NOT NULL REFERENCES listings(listing_id),
  tenant_id       uuid NOT NULL REFERENCES tenants(user_id),
  status          booking_status NOT NULL DEFAULT 'held',
  hold_expires_at timestamptz NOT NULL,
  note            text,
  created_at      timestamptz NOT NULL DEFAULT now(),
  updated_at      timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT chk_booking_hold CHECK (hold_expires_at > created_at)
);

CREATE TABLE tenancies (                      -- the actual handover / rental period
  tenancy_id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  listing_id          uuid NOT NULL REFERENCES listings(listing_id),
  tenant_id           uuid NOT NULL REFERENCES tenants(user_id),
  booking_id          uuid UNIQUE REFERENCES bookings(booking_id),
  handover_date       date NOT NULL,
  lease_end_date      date,
  agreed_monthly_rent numeric(12,2) NOT NULL CHECK (agreed_monthly_rent > 0),
  rent_frozen         boolean NOT NULL DEFAULT false,
  status              tenancy_status NOT NULL DEFAULT 'active',
  settled_at          timestamptz,              -- set once the tenant counts as "settled" (rating weight)
  ended_at            timestamptz,
  created_at          timestamptz NOT NULL DEFAULT now(),
  updated_at          timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT chk_tenancy_dates CHECK (lease_end_date IS NULL OR lease_end_date >= handover_date)
);

-- ---- The three availability relations ----
CREATE TABLE available_listings (
  listing_id      uuid PRIMARY KEY REFERENCES listings(listing_id) ON DELETE CASCADE,
  available_since date NOT NULL DEFAULT current_date,
  created_at      timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE upcoming_listings (              -- "soon to be available"
  listing_id              uuid PRIMARY KEY REFERENCES listings(listing_id) ON DELETE CASCADE,
  expected_available_date date NOT NULL,
  notes                   text,
  created_at              timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE occupied_listings (
  listing_id           uuid PRIMARY KEY REFERENCES listings(listing_id) ON DELETE CASCADE,
  tenancy_id           uuid UNIQUE REFERENCES tenancies(tenancy_id),
  occupied_since       date NOT NULL DEFAULT current_date,
  expected_vacancy_date date,
  created_at           timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE listing_state_history (
  history_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  listing_id uuid NOT NULL REFERENCES listings(listing_id) ON DELETE CASCADE,
  from_state listing_state,                     -- NULL = first publication
  to_state   listing_state NOT NULL,
  changed_by uuid REFERENCES users(id) ON DELETE SET NULL,
  changed_at timestamptz NOT NULL DEFAULT now()
);

-- Raw implicit-behavior log: feeds recommendations and the bounce metric.
CREATE TABLE listing_events (
  event_id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  listing_id    uuid NOT NULL REFERENCES listings(listing_id) ON DELETE CASCADE,
  user_id       uuid REFERENCES users(id) ON DELETE SET NULL,
  event_type    listing_event_type NOT NULL,
  dwell_seconds integer CHECK (dwell_seconds >= 0),
  session_id    text,
  metadata      jsonb,
  occurred_at   timestamptz NOT NULL DEFAULT now()
);

-- Aggregated engagement per listing, incl. the experimental bounce-based rating.
CREATE TABLE listing_metrics (
  listing_id         uuid PRIMARY KEY REFERENCES listings(listing_id) ON DELETE CASCADE,
  view_count         integer NOT NULL DEFAULT 0,
  save_count         integer NOT NULL DEFAULT 0,
  contact_count      integer NOT NULL DEFAULT 0,
  bounce_count       integer NOT NULL DEFAULT 0,
  bounce_rate        numeric GENERATED ALWAYS AS
                       (CASE WHEN view_count > 0 THEN bounce_count::numeric / view_count END) STORED,
  experimental_score numeric(3,2) CHECK (experimental_score BETWEEN 1 AND 5),
  updated_at         timestamptz NOT NULL DEFAULT now()
);


-- =====================================================================
-- 5. COMMUNICATION
-- =====================================================================

-- Permanent record of property-specific inquiries and host responses.
CREATE TABLE inquiries (
  inquiry_id     uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  listing_id     uuid NOT NULL REFERENCES listings(listing_id),
  tenant_id      uuid NOT NULL REFERENCES tenants(user_id),
  message        text NOT NULL,
  status         inquiry_status NOT NULL DEFAULT 'pending',
  host_response  text,
  responded_at   timestamptz,
  created_at     timestamptz NOT NULL DEFAULT now(),
  updated_at     timestamptz NOT NULL DEFAULT now()
);

-- Durable conversation record ("chat_history"): survives the 30-day message purge
-- so ratings can still prove that an interaction happened.
CREATE TABLE chat_conversations (
  conversation_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id       uuid NOT NULL REFERENCES tenants(user_id),
  host_id         uuid NOT NULL REFERENCES hosts(user_id),
  listing_id      uuid REFERENCES listings(listing_id),
  inquiry_id      uuid REFERENCES inquiries(inquiry_id),
  initiated_by    uuid NOT NULL REFERENCES users(id),
  message_count   integer NOT NULL DEFAULT 0,      -- lifetime count, not reduced by purge
  first_message_at timestamptz,
  last_message_at  timestamptz,
  last_purged_at   timestamptz,
  created_at      timestamptz NOT NULL DEFAULT now(),
  UNIQUE NULLS NOT DISTINCT (tenant_id, host_id, listing_id),
  CONSTRAINT chk_chat_initiator CHECK (initiated_by IN (tenant_id, host_id))
);

-- Ephemeral encrypted messages: auto-deleted after 30 days (see section 16).
-- Encryption/decryption is done in the backend; the DB only sees ciphertext.
CREATE TABLE chat_messages (
  message_id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  conversation_id uuid NOT NULL REFERENCES chat_conversations(conversation_id) ON DELETE CASCADE,
  sender_id       uuid NOT NULL REFERENCES users(id),
  ciphertext      bytea NOT NULL,
  nonce           bytea NOT NULL,
  key_version     smallint NOT NULL DEFAULT 1,
  sent_at         timestamptz NOT NULL DEFAULT now(),
  read_at         timestamptz,
  expires_at      timestamptz NOT NULL DEFAULT (now() + interval '30 days')
);


-- =====================================================================
-- 6. RATINGS & REPUTATION
-- =====================================================================

CREATE TABLE rating_dimensions (
  dimension_id smallint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  code         text      NOT NULL,
  name         text      NOT NULL,
  applies_to   user_role NOT NULL CHECK (applies_to IN ('tenant', 'host')),   -- role of the user being rated
  UNIQUE (code, applies_to)
);

-- Weight of a rating depends on how deep the interaction was (FR-07).
CREATE TABLE rating_weight_config (
  interaction_level interaction_level PRIMARY KEY,
  weight            numeric(4,2) NOT NULL CHECK (weight > 0)
);

CREATE TABLE ratings (
  rating_id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  rater_id          uuid NOT NULL REFERENCES users(id),
  ratee_id          uuid NOT NULL REFERENCES users(id),
  property_id       uuid REFERENCES properties(property_id),
  overall_score     smallint NOT NULL CHECK (overall_score BETWEEN 1 AND 5),
  comment           text,
  interaction_level interaction_level NOT NULL,
  weight            numeric(4,2) NOT NULL DEFAULT 1,       -- set by trigger from rating_weight_config
  -- evidence of a "legitimate interaction" (at least one required)
  conversation_id   uuid REFERENCES chat_conversations(conversation_id),
  inquiry_id        uuid REFERENCES inquiries(inquiry_id),
  booking_id        uuid REFERENCES bookings(booking_id),
  tenancy_id        uuid REFERENCES tenancies(tenancy_id),
  created_at        timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT chk_rating_not_self CHECK (rater_id <> ratee_id),
  CONSTRAINT chk_rating_evidence CHECK (num_nonnulls(conversation_id, inquiry_id, booking_id, tenancy_id) >= 1)
);

CREATE TABLE rating_scores (                -- per-dimension scores (communication, accuracy, ...)
  rating_id    uuid     NOT NULL REFERENCES ratings(rating_id) ON DELETE CASCADE,
  dimension_id smallint NOT NULL REFERENCES rating_dimensions(dimension_id),
  score        smallint NOT NULL CHECK (score BETWEEN 1 AND 5),
  PRIMARY KEY (rating_id, dimension_id)
);

-- Cached weighted reputation, maintained by trigger on ratings.
CREATE TABLE user_reputation (
  user_id      uuid PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  weighted_avg numeric(3,2),
  rating_count integer       NOT NULL DEFAULT 0,
  total_weight numeric(10,2) NOT NULL DEFAULT 0,
  updated_at   timestamptz   NOT NULL DEFAULT now()
);


-- =====================================================================
-- 7. TENANT ENGAGEMENT
-- =====================================================================

CREATE TABLE favorite_listings (
  tenant_id  uuid NOT NULL REFERENCES tenants(user_id) ON DELETE CASCADE,
  listing_id uuid NOT NULL REFERENCES listings(listing_id) ON DELETE CASCADE,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (tenant_id, listing_id)
);

CREATE TABLE saved_searches (
  search_id        uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id        uuid NOT NULL REFERENCES tenants(user_id) ON DELETE CASCADE,
  name             text NOT NULL,
  filters          jsonb NOT NULL,                     -- rent range, type, bedrooms, restrictions, amenities...
  center           geography(Point, 4326),             -- "within N km of X"
  radius_m         integer CHECK (radius_m > 0),
  notify_on_match  boolean NOT NULL DEFAULT true,
  last_notified_at timestamptz,
  created_at       timestamptz NOT NULL DEFAULT now(),
  updated_at       timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE notifications (
  notification_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id         uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  type            notification_type NOT NULL,
  title           text NOT NULL,
  body            text,
  payload         jsonb,
  is_read         boolean NOT NULL DEFAULT false,
  created_at      timestamptz NOT NULL DEFAULT now()
);

-- Comparator: listings, hosts or tenants (module map: "Listing / Host / Tenant Comparator")
CREATE TABLE comparison_sets (
  comparison_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id       uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  name          text,
  created_at    timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE comparison_items (
  item_id       uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  comparison_id uuid NOT NULL REFERENCES comparison_sets(comparison_id) ON DELETE CASCADE,
  listing_id    uuid REFERENCES listings(listing_id) ON DELETE CASCADE,
  user_id       uuid REFERENCES users(id) ON DELETE CASCADE,       -- when comparing hosts / tenants
  CONSTRAINT chk_comparison_one_target CHECK (num_nonnulls(listing_id, user_id) = 1),
  UNIQUE NULLS NOT DISTINCT (comparison_id, listing_id, user_id)
);


-- =====================================================================
-- 8. MODERATION, REPORTS, AUDIT
-- =====================================================================

CREATE TABLE reports (
  report_id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  reporter_id        uuid NOT NULL REFERENCES users(id),
  target_listing_id  uuid REFERENCES listings(listing_id),
  target_user_id     uuid REFERENCES users(id),
  report_type        report_type   NOT NULL,
  description        text,
  status             report_status NOT NULL DEFAULT 'open',
  assigned_admin_id  uuid REFERENCES users(id),
  resolution_note    text,
  created_at         timestamptz NOT NULL DEFAULT now(),
  resolved_at        timestamptz,
  CONSTRAINT chk_report_one_target CHECK (num_nonnulls(target_listing_id, target_user_id) = 1)
);

-- Warnings, suspensions, blacklisting, removals. admin_id NULL = automatic
-- action (e.g. repeated poor ratings).
CREATE TABLE moderation_actions (
  action_id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  action_type       moderation_action_type NOT NULL,
  target_user_id    uuid REFERENCES users(id),
  target_listing_id uuid REFERENCES listings(listing_id),
  admin_id          uuid REFERENCES users(id),
  report_id         uuid REFERENCES reports(report_id),
  reason            text NOT NULL,
  expires_at        timestamptz,
  created_at        timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT chk_moderation_one_target CHECK (num_nonnulls(target_user_id, target_listing_id) = 1)
);

-- Admin view of "users, interactions, transactions".
CREATE TABLE audit_log (
  log_id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  actor_id    uuid REFERENCES users(id) ON DELETE SET NULL,
  action      text NOT NULL,
  entity_type text NOT NULL,
  entity_id   text,
  details     jsonb,
  created_at  timestamptz NOT NULL DEFAULT now()
);


-- =====================================================================
-- 9. ML / ANALYTICS
-- =====================================================================

CREATE TABLE ml_models (
  model_id      smallint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name          text         NOT NULL,
  kind          ml_model_kind NOT NULL,
  version       text         NOT NULL,
  trained_at    timestamptz,
  metrics       jsonb,                                  -- RMSE, R², accuracy, ...
  artifact_path text,                                   -- Supabase Storage path of the serialized model
  is_active     boolean NOT NULL DEFAULT false,
  UNIQUE (name, version)
);

-- Cached per-listing analysis so it is not recomputed on every request.
-- Recompute only when listing_updated_at differs from listings.updated_at.
CREATE TABLE ml_listing_features (
  listing_id           uuid PRIMARY KEY REFERENCES listings(listing_id) ON DELETE CASCADE,
  model_id             smallint REFERENCES ml_models(model_id),
  rent_per_sqft        numeric(10,2),
  area_rent_percentile numeric(5,2) CHECK (area_rent_percentile BETWEEN 0 AND 100),
  predicted_rent       numeric(12,2),
  price_deviation_pct  numeric(7,2),
  price_assessment     price_assessment,
  cluster_id           integer,
  features             jsonb,                           -- encoded feature vector / extra attributes
  listing_updated_at   timestamptz NOT NULL,
  computed_at          timestamptz NOT NULL DEFAULT now()
);

-- Tenant <-> listing match score. One table serves both directions:
--   best-fit listings for a tenant  -> WHERE tenant_id = ? ORDER BY score DESC
--   best-fit tenants for a listing  -> WHERE listing_id = ? ORDER BY score DESC
CREATE TABLE recommendations (
  recommendation_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  tenant_id         uuid NOT NULL REFERENCES tenants(user_id) ON DELETE CASCADE,
  listing_id        uuid NOT NULL REFERENCES listings(listing_id) ON DELETE CASCADE,
  model_id          smallint REFERENCES ml_models(model_id),
  score             numeric(5,2) NOT NULL CHECK (score BETWEEN 0 AND 100),   -- "93% match"
  breakdown         jsonb,                              -- per-factor contributions
  generated_at      timestamptz NOT NULL DEFAULT now(),
  UNIQUE NULLS NOT DISTINCT (tenant_id, listing_id, model_id)
);

-- "Expected value for new listing": rent suggestions shown to hosts.
CREATE TABLE rent_estimates (
  estimate_id     uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  host_id         uuid NOT NULL REFERENCES hosts(user_id) ON DELETE CASCADE,
  property_id     uuid REFERENCES properties(property_id) ON DELETE SET NULL,
  input_features  jsonb NOT NULL,
  estimated_rent  numeric(12,2) NOT NULL,
  lower_bound     numeric(12,2),
  upper_bound     numeric(12,2),
  model_id        smallint REFERENCES ml_models(model_id),
  created_at      timestamptz NOT NULL DEFAULT now()
);

-- Area-level rental statistics snapshots (dashboard, heatmap, trends).
CREATE TABLE area_rental_stats (
  area_id                    integer NOT NULL REFERENCES areas(area_id) ON DELETE CASCADE,
  snapshot_date              date    NOT NULL,
  listing_count              integer NOT NULL,
  avg_rent                   numeric(12,2),
  median_rent                numeric(12,2),
  p25_rent                   numeric(12,2),
  p75_rent                   numeric(12,2),
  min_rent                   numeric(12,2),
  max_rent                   numeric(12,2),
  avg_size_sqft              numeric(10,2),
  avg_rent_per_sqft          numeric(10,2),
  property_type_distribution jsonb,                     -- {"flat_apartment": 41, "room": 7, ...}
  computed_at                timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (area_id, snapshot_date)
);


-- =====================================================================
-- 10. FUNCTIONS & TRIGGERS
-- =====================================================================

-- ---- generic updated_at ----
CREATE FUNCTION set_updated_at() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  NEW.updated_at := now();
  RETURN NEW;
END $$;

DO $$
DECLARE t text;
BEGIN
  FOR t IN
    SELECT c.table_name
    FROM information_schema.columns c
    JOIN information_schema.tables  tb
      ON tb.table_schema = c.table_schema AND tb.table_name = c.table_name
    WHERE c.table_schema = 'public' AND c.column_name = 'updated_at' AND tb.table_type = 'BASE TABLE'
  LOOP
    EXECUTE format(
      'CREATE TRIGGER trg_%1$s_updated_at BEFORE UPDATE ON public.%1$I
         FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()', t);
  END LOOP;
END $$;

-- ---- new Supabase auth user -> users + subtype + settings ----
-- Only 'tenant' or 'host' can be chosen at sign-up; admins are promoted manually.
CREATE FUNCTION fn_handle_new_auth_user() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
DECLARE
  v_role user_role := CASE WHEN NEW.raw_user_meta_data->>'role' = 'host'
                           THEN 'host'::user_role ELSE 'tenant'::user_role END;
BEGIN
  INSERT INTO users (id, role, full_name)
  VALUES (NEW.id, v_role,
          COALESCE(NULLIF(NEW.raw_user_meta_data->>'full_name', ''), split_part(NEW.email, '@', 1), 'New user'));

  IF v_role = 'host' THEN
    INSERT INTO hosts (user_id) VALUES (NEW.id);
  ELSE
    INSERT INTO tenants (user_id) VALUES (NEW.id);
  END IF;

  INSERT INTO user_settings (user_id) VALUES (NEW.id);
  RETURN NEW;
END $$;

CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE FUNCTION fn_handle_new_auth_user();

-- ---- listing availability: exclusive membership across the three relations ----
-- Inserting into one state table removes the listing from the other two and
-- records the transition. Moving a listing = INSERT into the destination.
CREATE FUNCTION fn_exclusive_listing_state() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  v_new listing_state := CASE TG_TABLE_NAME
                           WHEN 'available_listings' THEN 'available'::listing_state
                           WHEN 'upcoming_listings'  THEN 'upcoming'::listing_state
                           ELSE                           'occupied'::listing_state
                         END;
  v_old listing_state;
BEGIN
  IF TG_TABLE_NAME <> 'available_listings' THEN
    DELETE FROM available_listings WHERE listing_id = NEW.listing_id;
    IF FOUND THEN v_old := 'available'; END IF;
  END IF;
  IF TG_TABLE_NAME <> 'upcoming_listings' THEN
    DELETE FROM upcoming_listings WHERE listing_id = NEW.listing_id;
    IF FOUND THEN v_old := 'upcoming'; END IF;
  END IF;
  IF TG_TABLE_NAME <> 'occupied_listings' THEN
    DELETE FROM occupied_listings WHERE listing_id = NEW.listing_id;
    IF FOUND THEN v_old := 'occupied'; END IF;
  END IF;

  INSERT INTO listing_state_history (listing_id, from_state, to_state, changed_by)
  VALUES (NEW.listing_id, v_old, v_new, auth.uid());
  RETURN NEW;
END $$;

CREATE TRIGGER trg_available_exclusive BEFORE INSERT ON available_listings
  FOR EACH ROW EXECUTE FUNCTION fn_exclusive_listing_state();
CREATE TRIGGER trg_upcoming_exclusive  BEFORE INSERT ON upcoming_listings
  FOR EACH ROW EXECUTE FUNCTION fn_exclusive_listing_state();
CREATE TRIGGER trg_occupied_exclusive  BEFORE INSERT ON occupied_listings
  FOR EACH ROW EXECUTE FUNCTION fn_exclusive_listing_state();

-- ---- rating weight + cached reputation ----
CREATE FUNCTION fn_set_rating_weight() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  SELECT weight INTO NEW.weight
  FROM rating_weight_config WHERE interaction_level = NEW.interaction_level;
  RETURN NEW;
END $$;

CREATE TRIGGER trg_ratings_weight BEFORE INSERT OR UPDATE OF interaction_level ON ratings
  FOR EACH ROW EXECUTE FUNCTION fn_set_rating_weight();

CREATE FUNCTION fn_refresh_user_reputation() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  v_user uuid := CASE WHEN TG_OP = 'DELETE' THEN OLD.ratee_id ELSE NEW.ratee_id END;
BEGIN
  INSERT INTO user_reputation (user_id, weighted_avg, rating_count, total_weight, updated_at)
  SELECT v_user,
         round(sum(overall_score * weight) / NULLIF(sum(weight), 0), 2),
         count(*),
         COALESCE(sum(weight), 0),
         now()
  FROM ratings WHERE ratee_id = v_user
  ON CONFLICT (user_id) DO UPDATE
    SET weighted_avg = EXCLUDED.weighted_avg,
        rating_count = EXCLUDED.rating_count,
        total_weight = EXCLUDED.total_weight,
        updated_at   = EXCLUDED.updated_at;
  RETURN NULL;
END $$;

CREATE TRIGGER trg_ratings_reputation AFTER INSERT OR UPDATE OR DELETE ON ratings
  FOR EACH ROW EXECUTE FUNCTION fn_refresh_user_reputation();

-- ---- chat bookkeeping & 30-day purge ----
CREATE FUNCTION fn_chat_after_insert() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  UPDATE chat_conversations
     SET message_count    = message_count + 1,
         first_message_at = COALESCE(first_message_at, NEW.sent_at),
         last_message_at  = NEW.sent_at
   WHERE conversation_id = NEW.conversation_id;
  RETURN NEW;
END $$;

CREATE TRIGGER trg_chat_messages_after_insert AFTER INSERT ON chat_messages
  FOR EACH ROW EXECUTE FUNCTION fn_chat_after_insert();

CREATE FUNCTION purge_expired_chat_messages() RETURNS integer LANGUAGE plpgsql AS $$
DECLARE v_deleted integer;
BEGIN
  WITH del AS (
    DELETE FROM chat_messages WHERE expires_at < now() RETURNING conversation_id
  ), touched AS (
    SELECT DISTINCT conversation_id FROM del
  ), upd AS (
    UPDATE chat_conversations c SET last_purged_at = now()
    FROM touched t WHERE c.conversation_id = t.conversation_id
  )
  SELECT count(*) INTO v_deleted FROM del;
  RETURN v_deleted;
END $$;

-- ---- tenant <-> listing compatibility (FR-04: "no attribute contradicts") ----
-- Missing reputation (new user) never blocks. Blocks are checked both ways.
CREATE FUNCTION fn_is_compatible(p_tenant uuid, p_listing uuid) RETURNS boolean
LANGUAGE sql STABLE AS $$
  SELECT EXISTS (
    SELECT 1
    FROM tenants t
    JOIN listings l              ON l.listing_id = p_listing
    JOIN properties p            ON p.property_id = l.property_id
    JOIN listing_restrictions r  ON r.listing_id = l.listing_id
    LEFT JOIN tenant_preferences tp ON tp.tenant_id = t.user_id
    LEFT JOIN user_reputation trep  ON trep.user_id = t.user_id
    LEFT JOIN user_reputation hrep  ON hrep.user_id = p.host_id
    WHERE t.user_id = p_tenant
      AND (r.gender_policy = 'any'
           OR (r.gender_policy = 'male_only'   AND t.gender = 'male')
           OR (r.gender_policy = 'female_only' AND t.gender = 'female'))
      AND CASE t.household_type WHEN 'family'   THEN r.family_allowed
                                WHEN 'bachelor' THEN r.bachelor_allowed
                                WHEN 'couple'   THEN r.couples_allowed
                                ELSE true END
      AND CASE t.occupation WHEN 'student'              THEN r.students_allowed
                            WHEN 'working_professional' THEN r.professionals_allowed
                            ELSE true END
      AND (NOT t.has_pets     OR r.pets_allowed)
      AND (NOT t.has_children OR r.children_allowed)
      AND (NOT t.smokes       OR r.smoking_allowed)
      AND (COALESCE(tp.requires_rent_freeze, false) = false OR r.rent_freeze_allowed)
      AND (r.min_tenant_reputation IS NULL OR trep.weighted_avg IS NULL
           OR trep.weighted_avg >= r.min_tenant_reputation)
      AND (tp.min_host_reputation IS NULL OR hrep.weighted_avg IS NULL
           OR hrep.weighted_avg >= tp.min_host_reputation)
      AND NOT EXISTS (
            SELECT 1 FROM user_blocks b
            WHERE (b.blocker_id = t.user_id AND b.blocked_id = p.host_id)
               OR (b.blocker_id = p.host_id AND b.blocked_id = t.user_id))
  );
$$;

-- ---- engagement metrics rollup (run from a job) ----
CREATE FUNCTION fn_refresh_listing_metrics() RETURNS void LANGUAGE sql AS $$
  INSERT INTO listing_metrics (listing_id, view_count, save_count, contact_count, bounce_count, updated_at)
  SELECT listing_id,
         count(*) FILTER (WHERE event_type = 'view'),
         count(*) FILTER (WHERE event_type = 'save'),
         count(*) FILTER (WHERE event_type = 'contact'),
         count(*) FILTER (WHERE event_type = 'bounce'),
         now()
  FROM listing_events
  GROUP BY listing_id
  ON CONFLICT (listing_id) DO UPDATE
    SET view_count    = EXCLUDED.view_count,
        save_count    = EXCLUDED.save_count,
        contact_count = EXCLUDED.contact_count,
        bounce_count  = EXCLUDED.bounce_count,
        updated_at    = EXCLUDED.updated_at;
$$;

-- ---- area statistics snapshot (run daily) ----
CREATE FUNCTION fn_refresh_area_rental_stats(p_date date DEFAULT current_date) RETURNS void
LANGUAGE sql AS $$
  WITH base AS (
    SELECT p.area_id, pt.code AS type_code, l.monthly_rent, p.size_sqft
    FROM listings l
    JOIN available_listings al ON al.listing_id = l.listing_id
    JOIN properties p          ON p.property_id = l.property_id
    JOIN property_types pt     ON pt.type_id = p.type_id
    WHERE l.deleted_at IS NULL AND l.freshness_status <> 'expired' AND p.area_id IS NOT NULL
  ), type_counts AS (
    SELECT area_id, type_code, count(*) AS c FROM base GROUP BY area_id, type_code
  ), type_dist AS (
    SELECT area_id, jsonb_object_agg(type_code, c) AS dist FROM type_counts GROUP BY area_id
  ), agg AS (
    SELECT area_id,
           count(*)                                              AS n,
           avg(monthly_rent)                                     AS avg_rent,
           percentile_cont(0.5)  WITHIN GROUP (ORDER BY monthly_rent) AS median_rent,
           percentile_cont(0.25) WITHIN GROUP (ORDER BY monthly_rent) AS p25_rent,
           percentile_cont(0.75) WITHIN GROUP (ORDER BY monthly_rent) AS p75_rent,
           min(monthly_rent) AS min_rent,
           max(monthly_rent) AS max_rent,
           avg(size_sqft)    AS avg_size,
           avg(monthly_rent / NULLIF(size_sqft, 0)) AS avg_rpsf
    FROM base GROUP BY area_id
  )
  INSERT INTO area_rental_stats
    (area_id, snapshot_date, listing_count, avg_rent, median_rent, p25_rent, p75_rent,
     min_rent, max_rent, avg_size_sqft, avg_rent_per_sqft, property_type_distribution)
  SELECT a.area_id, p_date, a.n, round(a.avg_rent, 2), round(a.median_rent::numeric, 2),
         round(a.p25_rent::numeric, 2), round(a.p75_rent::numeric, 2),
         a.min_rent, a.max_rent, round(a.avg_size, 2), round(a.avg_rpsf, 2), d.dist
  FROM agg a JOIN type_dist d ON d.area_id = a.area_id
  ON CONFLICT (area_id, snapshot_date) DO UPDATE
    SET listing_count = EXCLUDED.listing_count, avg_rent = EXCLUDED.avg_rent,
        median_rent = EXCLUDED.median_rent, p25_rent = EXCLUDED.p25_rent,
        p75_rent = EXCLUDED.p75_rent, min_rent = EXCLUDED.min_rent, max_rent = EXCLUDED.max_rent,
        avg_size_sqft = EXCLUDED.avg_size_sqft, avg_rent_per_sqft = EXCLUDED.avg_rent_per_sqft,
        property_type_distribution = EXCLUDED.property_type_distribution, computed_at = now();
$$;

-- ---- authorization helpers (used by RLS) ----
CREATE FUNCTION fn_is_admin() RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public AS $$
  SELECT EXISTS (SELECT 1 FROM users WHERE id = auth.uid() AND role = 'admin');
$$;

CREATE FUNCTION fn_owns_property(p_property uuid) RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public AS $$
  SELECT EXISTS (SELECT 1 FROM properties WHERE property_id = p_property AND host_id = auth.uid());
$$;

CREATE FUNCTION fn_owns_listing(p_listing uuid) RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public AS $$
  SELECT EXISTS (
    SELECT 1 FROM listings l JOIN properties p ON p.property_id = l.property_id
    WHERE l.listing_id = p_listing AND p.host_id = auth.uid());
$$;


-- =====================================================================
-- 11. VIEWS
-- =====================================================================

-- Search / map source: only currently available, non-deleted, non-expired listings.
CREATE VIEW v_available_listings WITH (security_invoker = true) AS
SELECT
  l.listing_id, l.title, l.monthly_rent, l.security_deposit, l.service_charge,
  l.utilities_included, l.rent_negotiable,
  l.verification_status, l.freshness_status, l.last_verified_at,
  al.available_since, (current_date - al.available_since) AS days_on_market,
  p.property_id, p.host_id, pt.code AS property_type,
  p.size_sqft, p.bedrooms, p.bathrooms, p.balconies, p.floor_number, p.total_floors,
  p.furnishing, p.facing, p.gas_supply,
  CASE WHEN p.size_sqft > 0 THEN round(l.monthly_rent / p.size_sqft, 2) END AS rent_per_sqft,
  a.area_id, a.name AS area_name,
  p.location,
  ST_Y(p.location::geometry) AS latitude,
  ST_X(p.location::geometry) AS longitude,
  r.gender_policy, r.family_allowed, r.bachelor_allowed, r.couples_allowed,
  r.students_allowed, r.professionals_allowed, r.pets_allowed, r.children_allowed,
  r.smoking_allowed, r.rent_freeze_allowed, r.min_tenant_reputation,
  ur.weighted_avg AS host_rating, ur.rating_count AS host_rating_count,
  m.view_count, m.save_count, m.experimental_score
FROM listings l
JOIN available_listings al   ON al.listing_id = l.listing_id
JOIN properties p            ON p.property_id = l.property_id
JOIN property_types pt       ON pt.type_id = p.type_id
LEFT JOIN areas a            ON a.area_id = p.area_id
LEFT JOIN listing_restrictions r ON r.listing_id = l.listing_id
LEFT JOIN user_reputation ur ON ur.user_id = p.host_id
LEFT JOIN listing_metrics m  ON m.listing_id = l.listing_id
WHERE l.deleted_at IS NULL AND l.freshness_status <> 'expired';

-- Safe public profile (no phone / account status). Runs with owner rights on
-- purpose so it can expose these columns while users itself stays private.
CREATE VIEW v_public_profiles AS
SELECT u.id, u.role, COALESCE(u.display_name, u.full_name) AS name, u.avatar_url, u.bio,
       h.verification_status = 'verified' AS is_verified,
       ur.weighted_avg AS rating, ur.rating_count
FROM users u
LEFT JOIN hosts h ON h.user_id = u.id
LEFT JOIN user_reputation ur ON ur.user_id = u.id
WHERE u.account_status IN ('active', 'warned');


-- =====================================================================
-- 12. INDEXES
-- =====================================================================

-- geography / spatial (distance + map-bounds + area-constrained search)
CREATE INDEX idx_properties_location  ON properties USING gist (location);
CREATE INDEX idx_landmarks_location   ON landmarks  USING gist (location);
CREATE INDEX idx_areas_boundary       ON areas      USING gist (boundary);

-- search filters (price range, size, rooms, area, type)
CREATE INDEX idx_listings_rent        ON listings (monthly_rent) WHERE deleted_at IS NULL;
CREATE INDEX idx_listings_property    ON listings (property_id);
CREATE INDEX idx_listings_freshness   ON listings (freshness_status, verification_status) WHERE deleted_at IS NULL;
CREATE INDEX idx_listings_title_trgm  ON listings USING gin (title gin_trgm_ops);
CREATE INDEX idx_properties_host      ON properties (host_id);
CREATE INDEX idx_properties_area_type ON properties (area_id, type_id);
CREATE INDEX idx_properties_rooms     ON properties (bedrooms, bathrooms);
CREATE INDEX idx_properties_size      ON properties (size_sqft);
CREATE INDEX idx_areas_parent         ON areas (parent_area_id);

-- state relations
CREATE INDEX idx_available_since      ON available_listings (available_since);
CREATE INDEX idx_upcoming_date        ON upcoming_listings  (expected_available_date);
CREATE INDEX idx_occupied_vacancy     ON occupied_listings  (expected_vacancy_date);
CREATE INDEX idx_state_history_listing ON listing_state_history (listing_id, changed_at DESC);

-- one cover photo per property
CREATE UNIQUE INDEX uq_property_cover ON property_media (property_id) WHERE is_cover;
CREATE INDEX idx_property_media_property ON property_media (property_id, sort_order);

-- booking / tenancy exclusivity
CREATE UNIQUE INDEX uq_booking_one_active_per_listing ON bookings (listing_id) WHERE status IN ('held', 'confirmed');
CREATE UNIQUE INDEX uq_tenancy_one_active_per_listing ON tenancies (listing_id) WHERE status = 'active';
CREATE INDEX idx_bookings_tenant  ON bookings (tenant_id);
CREATE INDEX idx_tenancies_tenant ON tenancies (tenant_id);

-- communication
CREATE INDEX idx_inquiries_listing ON inquiries (listing_id, status);
CREATE INDEX idx_inquiries_tenant  ON inquiries (tenant_id, created_at DESC);
CREATE INDEX idx_chat_conv_host    ON chat_conversations (host_id);
CREATE INDEX idx_chat_conv_tenant  ON chat_conversations (tenant_id);
CREATE INDEX idx_chat_msgs_conv    ON chat_messages (conversation_id, sent_at);
CREATE INDEX idx_chat_msgs_expiry  ON chat_messages (expires_at);

-- ratings (one rating per interaction evidence)
CREATE INDEX idx_ratings_ratee ON ratings (ratee_id);
CREATE UNIQUE INDEX uq_rating_tenancy      ON ratings (rater_id, ratee_id, tenancy_id)      WHERE tenancy_id IS NOT NULL;
CREATE UNIQUE INDEX uq_rating_booking      ON ratings (rater_id, ratee_id, booking_id)      WHERE booking_id IS NOT NULL;
CREATE UNIQUE INDEX uq_rating_inquiry      ON ratings (rater_id, ratee_id, inquiry_id)      WHERE inquiry_id IS NOT NULL;
CREATE UNIQUE INDEX uq_rating_conversation ON ratings (rater_id, ratee_id, conversation_id) WHERE conversation_id IS NOT NULL;

-- engagement & recommendations
CREATE INDEX idx_events_listing_time ON listing_events (listing_id, occurred_at DESC);
CREATE INDEX idx_events_user_time    ON listing_events (user_id, occurred_at DESC);
CREATE INDEX idx_reco_tenant_score   ON recommendations (tenant_id, score DESC);
CREATE INDEX idx_reco_listing_score  ON recommendations (listing_id, score DESC);
CREATE INDEX idx_favorites_listing   ON favorite_listings (listing_id);
CREATE INDEX idx_saved_searches_tenant ON saved_searches (tenant_id) WHERE notify_on_match;
CREATE INDEX idx_notifications_user  ON notifications (user_id, is_read, created_at DESC);
CREATE INDEX idx_ml_features_cluster ON ml_listing_features (cluster_id);

-- moderation
CREATE INDEX idx_reports_status     ON reports (status, created_at);
CREATE INDEX idx_reports_listing    ON reports (target_listing_id);
CREATE INDEX idx_reports_user       ON reports (target_user_id);
CREATE INDEX idx_moderation_user    ON moderation_actions (target_user_id, created_at DESC);
CREATE INDEX idx_audit_entity       ON audit_log (entity_type, entity_id, created_at DESC);


-- =====================================================================
-- 13. SEED DATA
-- =====================================================================

INSERT INTO property_types (code, name, name_bn) VALUES
  ('flat_apartment', 'Flat / Apartment', 'ফ্ল্যাট / অ্যাপার্টমেন্ট'),
  ('house',          'House',            'বাড়ি'),
  ('room',           'Room',             'রুম'),
  ('sublet',         'Sublet',           'সাবলেট'),
  ('hostel_mess',    'Hostel / Mess',    'হোস্টেল / মেস'),
  ('studio',         'Studio',           'স্টুডিও');

INSERT INTO amenities (code, name, category) VALUES
  ('car_parking',       'Car parking',           'utility'),
  ('motorcycle_parking','Motorcycle parking',    'utility'),
  ('lift',              'Lift / elevator',       'utility'),
  ('generator',         'Generator backup',      'utility'),
  ('water_24h',         '24-hour water supply',  'utility'),
  ('internet_ready',    'Internet ready',        'utility'),
  ('security_guard',    'Security guard',        'security'),
  ('cctv',              'CCTV',                  'security'),
  ('intercom',          'Intercom',              'security'),
  ('fire_exit',         'Fire exit',             'security'),
  ('rooftop_access',    'Rooftop access',        'comfort'),
  ('air_conditioning',  'Air conditioning',      'comfort'),
  ('geyser',            'Geyser / water heater', 'comfort'),
  ('gym',               'Gym',                   'comfort');

INSERT INTO rating_dimensions (code, name, applies_to) VALUES
  ('communication',       'Communication',                'host'),
  ('listing_accuracy',    'Accuracy of listing information','host'),
  ('reliability',         'Reliability',                  'host'),
  ('property_condition',  'Property condition',           'host'),
  ('communication',       'Communication',                'tenant'),
  ('reliability',         'Reliability / timely payment', 'tenant'),
  ('property_care',       'Care of the property',         'tenant'),
  ('rule_adherence',      'Adherence to rules',           'tenant');

-- Starting weights (tune later): chat < booking < handover < settled tenant.
INSERT INTO rating_weight_config (interaction_level, weight) VALUES
  ('chat_only', 0.25), ('booked', 0.50), ('handed_over', 1.00), ('settled_tenant', 1.50);

-- A starter set of Dhaka neighborhoods (boundaries/centroids to be loaded from GIS data).
INSERT INTO areas (name, name_bn, level) VALUES
  ('Mirpur','মিরপুর','neighborhood'), ('Dhanmondi','ধানমন্ডি','neighborhood'),
  ('Gulshan','গুলশান','neighborhood'), ('Banani','বনানী','neighborhood'),
  ('Uttara','উত্তরা','neighborhood'),  ('Mohammadpur','মোহাম্মদপুর','neighborhood'),
  ('Badda','বাড্ডা','neighborhood'),    ('Bashundhara','বসুন্ধরা','neighborhood'),
  ('Motijheel','মতিঝিল','neighborhood'),('Farmgate','ফার্মগেট','neighborhood'),
  ('Malibagh','মালিবাগ','neighborhood'), ('Rampura','রামপুরা','neighborhood'),
  ('Mohakhali','মহাখালী','neighborhood'),('Khilgaon','খিলগাঁও','neighborhood'),
  ('Lalmatia','লালমাটিয়া','neighborhood')
ON CONFLICT DO NOTHING;


-- =====================================================================
-- 14. ROW LEVEL SECURITY
--     Deny-by-default on every table. The FastAPI backend (service role)
--     bypasses RLS; these policies protect direct client access and enforce
--     "users cannot read or modify other users' data" (NFR-02).
--     Tables with no policy below are backend-only.
-- =====================================================================

DO $$
DECLARE t text;
BEGIN
  FOR t IN SELECT tablename FROM pg_tables WHERE schemaname = 'public' LOOP
    EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', t);
  END LOOP;
END $$;

-- Read-only reference & browse data for signed-in users
DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY[
    'areas','landmarks','property_types','amenities','eula_versions','rating_dimensions',
    'property_amenities','property_media','property_landmarks','properties',
    'listing_restrictions','available_listings','upcoming_listings','occupied_listings',
    'listing_metrics','user_reputation','ratings','rating_scores','area_rental_stats',
    'ml_listing_features'
  ] LOOP
    EXECUTE format('CREATE POLICY read_%1$s ON public.%1$I FOR SELECT TO authenticated USING (true)', t);
  END LOOP;
END $$;

-- users: self-service profile; sensitive columns (role, account_status) not client-writable
CREATE POLICY users_select_self  ON users FOR SELECT TO authenticated USING (id = auth.uid() OR fn_is_admin());
CREATE POLICY users_update_self  ON users FOR UPDATE TO authenticated USING (id = auth.uid()) WITH CHECK (id = auth.uid());
REVOKE UPDATE ON users FROM authenticated;
GRANT  UPDATE (full_name, display_name, phone, avatar_url, bio) ON users TO authenticated;

CREATE POLICY user_settings_self ON user_settings FOR ALL TO authenticated USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());
CREATE POLICY tenants_self       ON tenants       FOR ALL TO authenticated USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());
CREATE POLICY hosts_select       ON hosts         FOR SELECT TO authenticated USING (true);
CREATE POLICY hosts_update_self  ON hosts         FOR UPDATE TO authenticated USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());
REVOKE UPDATE ON hosts FROM authenticated;
GRANT  UPDATE (provider_type) ON hosts TO authenticated;

CREATE POLICY tenant_prefs_self  ON tenant_preferences FOR ALL TO authenticated USING (tenant_id = auth.uid()) WITH CHECK (tenant_id = auth.uid());
CREATE POLICY host_prefs_self    ON host_tenant_preferences FOR ALL TO authenticated USING (host_id = auth.uid()) WITH CHECK (host_id = auth.uid());
CREATE POLICY blocks_self        ON user_blocks FOR ALL TO authenticated USING (blocker_id = auth.uid()) WITH CHECK (blocker_id = auth.uid());

-- properties & listings: hosts manage their own
CREATE POLICY properties_write_own ON properties FOR ALL TO authenticated
  USING (host_id = auth.uid()) WITH CHECK (host_id = auth.uid());
CREATE POLICY listings_read ON listings FOR SELECT TO authenticated
  USING (deleted_at IS NULL OR fn_owns_property(property_id) OR fn_is_admin());
CREATE POLICY listings_write_own ON listings FOR ALL TO authenticated
  USING (fn_owns_property(property_id)) WITH CHECK (fn_owns_property(property_id));
CREATE POLICY restrictions_write_own ON listing_restrictions FOR ALL TO authenticated
  USING (fn_owns_listing(listing_id)) WITH CHECK (fn_owns_listing(listing_id));

-- tenant engagement
CREATE POLICY favorites_self ON favorite_listings FOR ALL TO authenticated USING (tenant_id = auth.uid()) WITH CHECK (tenant_id = auth.uid());
CREATE POLICY saved_searches_self ON saved_searches FOR ALL TO authenticated USING (tenant_id = auth.uid()) WITH CHECK (tenant_id = auth.uid());
CREATE POLICY notifications_self ON notifications FOR SELECT TO authenticated USING (user_id = auth.uid());
CREATE POLICY recommendations_self ON recommendations FOR SELECT TO authenticated
  USING (tenant_id = auth.uid() OR fn_owns_listing(listing_id));

-- inquiries & chat: participants only
CREATE POLICY inquiries_participants_read ON inquiries FOR SELECT TO authenticated
  USING (tenant_id = auth.uid() OR fn_owns_listing(listing_id));
CREATE POLICY inquiries_tenant_insert ON inquiries FOR INSERT TO authenticated WITH CHECK (tenant_id = auth.uid());
CREATE POLICY inquiries_host_respond ON inquiries FOR UPDATE TO authenticated
  USING (fn_owns_listing(listing_id)) WITH CHECK (fn_owns_listing(listing_id));

CREATE POLICY chat_conv_participants ON chat_conversations FOR SELECT TO authenticated
  USING (tenant_id = auth.uid() OR host_id = auth.uid());
CREATE POLICY chat_msg_read ON chat_messages FOR SELECT TO authenticated
  USING (EXISTS (SELECT 1 FROM chat_conversations c WHERE c.conversation_id = chat_messages.conversation_id
                 AND auth.uid() IN (c.tenant_id, c.host_id)));
CREATE POLICY chat_msg_insert ON chat_messages FOR INSERT TO authenticated
  WITH CHECK (sender_id = auth.uid() AND EXISTS (SELECT 1 FROM chat_conversations c
                 WHERE c.conversation_id = chat_messages.conversation_id AND auth.uid() IN (c.tenant_id, c.host_id)));

-- ratings & reports: write as yourself only
CREATE POLICY ratings_insert_self ON ratings FOR INSERT TO authenticated WITH CHECK (rater_id = auth.uid());
CREATE POLICY reports_insert_self ON reports FOR INSERT TO authenticated WITH CHECK (reporter_id = auth.uid());
CREATE POLICY reports_read_own    ON reports FOR SELECT TO authenticated USING (reporter_id = auth.uid() OR fn_is_admin());


-- =====================================================================
-- 15. SCHEDULED JOBS  (pg_cron — enable under Database > Extensions first)
-- =====================================================================
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'pg_cron') THEN
    PERFORM cron.schedule('bashakoi-purge-chat',      '0 3 * * *',  'SELECT public.purge_expired_chat_messages()');
    PERFORM cron.schedule('bashakoi-area-stats',      '30 3 * * *', 'SELECT public.fn_refresh_area_rental_stats()');
    PERFORM cron.schedule('bashakoi-listing-metrics', '*/30 * * * *','SELECT public.fn_refresh_listing_metrics()');
    -- Suggested (add when ready): expire stale bookings (hold_expires_at < now()),
    -- mark listings 'possibly_outdated' / 'expired' from last_verified_at / expires_at.
  ELSE
    RAISE NOTICE 'pg_cron not enabled: schedule purge_expired_chat_messages() and the refresh functions manually.';
  END IF;
END $$;