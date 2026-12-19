import { useCallback, useMemo } from "react";
import { useSearchParams } from "react-router-dom";

export type FilterValue = string | number | boolean | string[] | number[] | undefined;
export type Filters = Record<string, FilterValue>;

const NUMERIC = /(_min|_max|_id|_lat|_lng|_m)$|^(page|page_size)$/;
const BOOLEAN = /^(allow_|verified_only$|compatible_only$)/;
/** Keys that hold several values (`?amenity_codes=wifi&amenity_codes=gas`). */
const ARRAY = new Set(["ids", "area_ids", "type_codes", "furnishing", "amenity_codes"]);
const NUMERIC_ARRAY = new Set(["area_ids"]);

export function parseFilters(params: URLSearchParams, keys: string[]): Filters {
  const out: Filters = {};
  for (const key of keys) {
    const all = params.getAll(key).filter((v) => v !== "");
    if (all.length === 0) continue;
    if (ARRAY.has(key)) {
      out[key] = NUMERIC_ARRAY.has(key) ? all.map(Number).filter((n) => !Number.isNaN(n)) : all;
    } else if (BOOLEAN.test(key)) {
      out[key] = all[0] === "true";
    } else if (NUMERIC.test(key) || key === "bedrooms" || key === "bathrooms") {
      const n = Number(all[0]);
      if (!Number.isNaN(n)) out[key] = n;
    } else {
      out[key] = all[0];
    }
  }
  return out;
}

export function serializeFilters(filters: Filters, base?: URLSearchParams): URLSearchParams {
  const next = new URLSearchParams(base);
  for (const [key, value] of Object.entries(filters)) {
    next.delete(key);
    if (value === undefined || value === "" || (Array.isArray(value) && value.length === 0)) continue;
    if (Array.isArray(value)) for (const v of value) next.append(key, String(v));
    else next.set(key, String(value));
  }
  return next;
}

/**
 * Filters live in the URL so a search can be shared and survives reload.
 * Changing any filter other than `page` resets to page 1.
 */
export function useUrlFilters(keys: string[]) {
  const [params, setParams] = useSearchParams();
  const signature = keys.join(",");
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const filters = useMemo(() => parseFilters(params, keys), [params, signature]);

  const setFilters = useCallback(
    (patch: Filters) => {
      const resetsPage = Object.keys(patch).some((k) => k !== "page");
      setParams(serializeFilters(resetsPage ? { ...patch, page: undefined } : patch, params), {
        replace: true,
      });
    },
    [params, setParams],
  );

  const reset = useCallback(() => {
    const next = new URLSearchParams(params);
    for (const key of keys) next.delete(key);
    setParams(next, { replace: true });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params, setParams, signature]);

  return { filters, setFilters, reset };
}
