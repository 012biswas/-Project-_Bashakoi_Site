import { useTranslation } from "react-i18next";
import { Link, Outlet } from "react-router-dom";

import { Logo } from "@/shared/brand/Logo";
import { GeometricBackground } from "@/shared/components/GeometricBackground";
import { PageTransition } from "@/shared/components/PageTransition";
import { ThemeToggle } from "@/shared/components/ThemeToggle";
import { Panel } from "@/shared/ui/Panel";

/** Logo and tagline on the left, the form in one large panel on the right. */
export function AuthLayout() {
  const { t } = useTranslation();
  return (
    <div className="flex min-h-screen flex-col gap-6 p-4 text-foreground md:flex-row md:p-6">
      <GeometricBackground />
      <div className="flex flex-col gap-8 md:w-2/5 md:p-6">
        <div className="flex items-center justify-between">
          <Link to="/">
            <Logo size="lg" />
          </Link>
          <ThemeToggle />
        </div>
        <p className="max-w-sm text-2xl md:my-auto md:text-3xl">{t("auth.tagline")}</p>
      </div>
      <Panel className="flex flex-1 flex-col">
        <div className="m-auto w-full max-w-sm py-6">
          <PageTransition>
            <Outlet />
          </PageTransition>
        </div>
        <p className="text-center text-xs text-muted">
          {t("auth.legal")}{" "}
          <Link to="/eula" className="underline">
            {t("auth.terms")}
          </Link>
        </p>
      </Panel>
    </div>
  );
}
