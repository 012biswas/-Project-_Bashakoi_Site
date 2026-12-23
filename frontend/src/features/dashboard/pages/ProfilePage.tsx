import { useForm } from "react-hook-form";
import { useTranslation } from "react-i18next";

import type { components } from "@/api/schema";
import { ProfileFields } from "@/features/dashboard/components/ProfileFields";
import { useProfile, useUpdateProfile } from "@/features/dashboard/hooks";
import { LoadingBoundary } from "@/shared/components/LoadingBoundary";
import { Button } from "@/shared/ui/Button";
import { PageHeader } from "@/shared/ui/PageHeader";
import { Skeleton } from "@/shared/ui/Skeleton";

export function ProfilePage() {
  const { t } = useTranslation();
  const query = useProfile();
  const save = useUpdateProfile();
  const data = query.data;
  const form = useForm<components["schemas"]["ProfileUpdate"]>({
    values: data
      ? {
          full_name: data.full_name,
          display_name: data.display_name ?? "",
          phone: data.phone ?? "",
          bio: data.bio ?? "",
          gender: data.gender ?? "undisclosed",
          household_type: data.household_type ?? undefined,
          provider_type: data.provider_type ?? "owner",
        }
      : undefined,
  });

  return (
    <section className="max-w-2xl">
      <PageHeader title={t("profile.title")} />
      <LoadingBoundary query={query} skeleton={<Skeleton className="h-64 w-full" />}>
        {() => (
          <form
            className="flex flex-col gap-4"
            onSubmit={form.handleSubmit((values) =>
              save.mutate({ ...values, household_type: values.household_type || undefined }),
            )}
          >
            <ProfileFields form={form} role={data?.role} />
            {save.isError ? <p className="text-sm text-danger">{save.error.message}</p> : null}
            {save.isSuccess ? <p className="text-sm text-muted">{t("common.saved")}</p> : null}
            <Button type="submit" className="self-start" disabled={save.isPending}>
              {t("common.save")}
            </Button>
          </form>
        )}
      </LoadingBoundary>
    </section>
  );
}
