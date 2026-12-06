import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

export function LandingPage() {
  const { t } = useTranslation();
  return (
    <section className="mx-auto max-w-lg px-4 py-16">
      <h1 className="text-2xl font-semibold">{t("app.name")}</h1>
      <div className="mt-6 flex gap-4 text-sm">
        <Link to="/login">{t("auth.login")}</Link>
        <Link to="/signup">{t("auth.signup")}</Link>
      </div>
    </section>
  );
}
