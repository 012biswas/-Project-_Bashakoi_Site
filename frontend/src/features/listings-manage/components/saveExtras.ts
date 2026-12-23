import { client } from "@/api/client";
import { unwrap } from "@/api/unwrap";
import type { ListingFormValues } from "@/features/listings-manage/components/formModel";

/** After the fields are saved: upload photos, then move to the chosen state. */
export async function saveExtras(id: string, values: ListingFormValues, files: File[], previousState: string) {
  for (const file of files) {
    const body = new FormData();
    body.append("file", file);
    unwrap(
      await client.POST("/listings/{listing_id}/media", {
        params: { path: { listing_id: id } },
        body: body as never,
        bodySerializer: (b) => b as unknown as FormData,
      }),
    );
  }
  if (values.state !== "draft" && values.state !== previousState) {
    unwrap(
      await client.POST("/listings/{listing_id}/state", {
        params: { path: { listing_id: id } },
        body: { to: values.state, expected_available_date: values.expected_available_date || null },
      }),
    );
  }
}
