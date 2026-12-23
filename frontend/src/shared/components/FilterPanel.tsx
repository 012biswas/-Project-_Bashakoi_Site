import { SlidersHorizontal } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import { useReference } from "@/features/browse/hooks";
import { FilterField } from "@/shared/components/FilterField";
import { listingFilterConfig, type FilterField as Config } from "@/shared/components/filterConfig";
import type { Filters } from "@/shared/hooks/useUrlFilters";
import { Button } from "@/shared/ui/Button";

/** One filter bar for list and map. Changes are written straight to the URL. */
export function FilterPanel({
  filters,
  onChange,
  onReset,
}: {
  filters: Filters;
  onChange: (patch: Filters) => void;
  onReset: () => void;
}) {
  const { t } = useTranslation();
  const [more, setMore] = useState(false);
  const reference = useReference();
  const optionsFor = ({ type }: Config) => {
    if (type === "area") return (reference.data?.areas ?? []).map((a) => ({ value: a.area_id, label: a.name }));
    if (type === "propertyType") {
      return (reference.data?.property_types ?? []).map((p) => ({ value: p.code, label: p.name }));
    }
    return [];
  };

  return (
    <div className="mb-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        {listingFilterConfig
          .filter((field) => field.primary || more)
          .map((field) => (
            <FilterField
              key={field.key}
              field={field}
              value={filters[field.key]}
              options={optionsFor(field)}
              onChange={(value) => onChange({ [field.key]: value })}
            />
          ))}
      </div>
      <div className="mt-2 flex gap-2">
        <Button variant="ghost" size="sm" aria-expanded={more} onClick={() => setMore(!more)}>
          <SlidersHorizontal aria-hidden className="h-4 w-4" />
          {t(more ? "filters.less" : "filters.more")}
        </Button>
        <Button variant="ghost" size="sm" onClick={onReset}>
          {t("filters.clear")}
        </Button>
      </div>
    </div>
  );
}
