import { useTranslation } from "react-i18next";

import { EmptyState } from "@/shared/ui/EmptyState";
import { PageHeader } from "@/shared/ui/PageHeader";

export function PlaceholderPage({ titleKey }: { titleKey: string }) {
  const { t } = useTranslation();
  return (
    <section>
      <PageHeader title={t(titleKey)} />
      <EmptyState title={t("placeholder.title")} description={t("placeholder.body")} />
    </section>
  );
}
