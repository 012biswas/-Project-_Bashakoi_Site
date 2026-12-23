import { useTranslation } from "react-i18next";

import type { components } from "@/api/schema";
import { formatSqft } from "@/shared/lib/format";
import { Badge } from "@/shared/ui/Badge";

export function ListingFacts({ listing }: { listing: components["schemas"]["ListingDetail"] }) {
  const { t } = useTranslation();
  const facts = [
    [t("filters.type"), listing.property_type],
    [t("filters.beds"), listing.bedrooms],
    [t("filters.baths"), listing.bathrooms],
    [t("listing.size"), listing.size_sqft != null ? formatSqft(listing.size_sqft) : null],
  ].filter(([, value]) => value != null);

  return (
    <div>
      <dl className="grid grid-cols-2 gap-3 border-y border-border py-3 md:grid-cols-4">
        {facts.map(([label, value]) => (
          <div key={String(label)}>
            <dt className="text-xs text-muted">{label}</dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>
      {listing.amenities?.length ? (
        <ul className="mt-3 flex flex-wrap gap-2">
          {listing.amenities.map((amenity) => (
            <li key={amenity}>
              <Badge>{amenity}</Badge>
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}
