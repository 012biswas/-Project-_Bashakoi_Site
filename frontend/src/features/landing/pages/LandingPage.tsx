import { useTranslation } from "react-i18next";

import { Button } from "@/shared/ui/Button";

export function LandingPage() {
  const { t } = useTranslation();
  return (
    <section className="mx-auto max-w-3xl px-4 py-16">
      <h1 className="text-3xl font-semibold tracking-tight md:text-4xl">{t("landing.headline")}</h1>
      <p className="mt-3 text-muted">BashaKoi — presentation shell (I0). Auth and browse come next.</p>
      <div className="mt-8 flex gap-3">
        <a href="/signup">
          <Button type="button">{t("landing.cta")}</Button>
        </a>
        <a href="/health" className="text-sm text-primary underline self-center">
          {t("health.title")}
        </a>
      </div>
    </section>
  );
}
