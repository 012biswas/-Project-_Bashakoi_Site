import { useTranslation } from "react-i18next";
import { useParams } from "react-router-dom";

import { InquiryForm } from "@/features/browse/components/InquiryForm";
import { ListingFacts } from "@/features/browse/components/ListingFacts";
import { useListingDetail } from "@/features/browse/hooks";
import { MapCanvas } from "@/features/map/components/MapCanvas";
import { useCan } from "@/shared/auth/useCan";
import { LoadingBoundary } from "@/shared/components/LoadingBoundary";
import { PhotoGallery } from "@/shared/components/PhotoGallery";
import { formatMoney } from "@/shared/lib/format";
import { Card } from "@/shared/ui/Card";
import { PageHeader } from "@/shared/ui/PageHeader";
import { Skeleton } from "@/shared/ui/Skeleton";

export function ListingDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { t } = useTranslation();
  const canInquire = useCan("inquiry.send");
  const query = useListingDetail(id);
  const item = query.data;

  return (
    <LoadingBoundary query={query} skeleton={<Skeleton className="h-64 w-full" />}>
      {() =>
        item ? (
          <section>
            <PageHeader
              title={item.title}
              description={[item.address_line, item.area_name].filter(Boolean).join(", ")}
              actions={<p className="text-2xl text-primary">{formatMoney(item.monthly_rent)}</p>}
            />
            <div className="grid gap-5 lg:grid-cols-3">
              <div className="flex flex-col gap-5 lg:col-span-2">
                <PhotoGallery media={item.media ?? []} alt={item.title} />
                <ListingFacts listing={item} />
                {item.description ? <p className="text-sm">{item.description}</p> : null}
              </div>
              <div className="flex flex-col gap-4">
                {item.latitude != null && item.longitude != null ? (
                  <div className="h-64 border border-border">
                    <MapCanvas pins={[{ id: item.listing_id, lat: item.latitude, lng: item.longitude }]} />
                  </div>
                ) : null}
                {canInquire ? (
                  <Card>
                    <InquiryForm listingId={item.listing_id} hostName={item.host_name} />
                  </Card>
                ) : item.host_name ? (
                  <p className="text-sm text-muted">{t("listing.postedBy", { name: item.host_name })}</p>
                ) : null}
              </div>
            </div>
          </section>
        ) : null
      }
    </LoadingBoundary>
  );
}
