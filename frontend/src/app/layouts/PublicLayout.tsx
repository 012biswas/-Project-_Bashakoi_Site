import { useTranslation } from "react-i18next";
import { Link, Outlet } from "react-router-dom";

import { PageTransition } from "@/shared/components/PageTransition";
import { ThemeToggle } from "@/shared/components/ThemeToggle";
import { Logo } from "@/shared/brand/Logo";
import { ButtonLink } from "@/shared/ui/ButtonLink";

export function PublicLayout() {
  const { t } = useTranslation();
  return (
    <div className="flex min-h-screen flex-col text-foreground">
      <header className="mx-auto flex w-full max-w-6xl items-center justify-between gap-3 px-4 py-4">
        <Link to="/">
          <Logo />
        </Link>
        <nav className="flex items-center gap-2">
          <ThemeToggle />
          <ButtonLink to="/login" variant="ghost">
            {t("auth.login")}
          </ButtonLink>
          <ButtonLink to="/signup">{t("auth.signup")}</ButtonLink>
        </nav>
      </header>
      <main className="flex-1">
        <PageTransition>
          <Outlet />
        </PageTransition>
      </main>
      <footer className="mx-auto w-full max-w-6xl px-4 py-4 text-xs text-muted">{t("app.footer")}</footer>
    </div>
  );
}
