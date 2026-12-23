-- 001: "upcoming" listings view with the same columns as v_available_listings,
-- so browse can reuse one query builder with a `source` switch.
-- Additive only: does not touch 000_schema.sql objects.
CREATE OR REPLACE VIEW v_upcoming_listings WITH (security_invoker = true) AS
SELECT
  l.listing_id, l.title, l.monthly_rent, l.security_deposit, l.service_charge,
  l.utilities_included, l.rent_negotiable,
  l.verification_status, l.freshness_status, l.last_verified_at,
  NULL::date    AS available_since,
  NULL::integer AS days_on_market,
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
  m.view_count, m.save_count, m.experimental_score,
  ul.expected_available_date
FROM listings l
JOIN upcoming_listings ul    ON ul.listing_id = l.listing_id
JOIN properties p            ON p.property_id = l.property_id
JOIN property_types pt       ON pt.type_id = p.type_id
LEFT JOIN areas a            ON a.area_id = p.area_id
LEFT JOIN listing_restrictions r ON r.listing_id = l.listing_id
LEFT JOIN user_reputation ur ON ur.user_id = p.host_id
LEFT JOIN listing_metrics m  ON m.listing_id = l.listing_id
WHERE l.deleted_at IS NULL AND l.freshness_status <> 'expired';
