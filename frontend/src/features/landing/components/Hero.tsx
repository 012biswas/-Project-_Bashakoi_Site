import { useTranslation } from "react-i18next";

import { useTheme } from "@/shared/hooks/useTheme";
import { ButtonLink } from "@/shared/ui/ButtonLink";

export function Hero() {
  const { t } = useTranslation();
  const dark = useTheme().resolved === "dark";
  return (
    <section className="grid items-center gap-8 py-8 md:grid-cols-2 md:py-14">
      <div className="flex flex-col items-center text-center">
        <h1 className="text-4xl leading-tight md:text-5xl">{t("landing.title")}</h1>
        <p className="mt-4 max-w-md text-lg text-muted">{t("landing.subtitle")}</p>
        <ButtonLink to="/signup" size="lg" className="mt-8">
          {t("landing.cta")}
        </ButtonLink>
      </div>
      <img
        src={dark ? "/images/hero-night.png" : "/images/hero-light.jpg"}
        alt={t(dark ? "landing.photo.night" : "landing.photo.day")}
        className="h-96 w-full rounded-panel object-cover md:h-[34rem]"
      />
    </section>
  );
}
