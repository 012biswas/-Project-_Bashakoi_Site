import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Navigate, useLocation } from "react-router-dom";

import { useAuthStore } from "@/shared/stores/authStore";

type Props = {
  children: ReactNode;
  /** Optional capability the user must hold (e.g. "admin.*"); otherwise back to the dashboard. */
  cap?: string;
};

/**
 * Sends signed-out visitors to /login?next=…, users who still owe the current EULA to /eula,
 * and users lacking `cap` to the dashboard — once the session check has finished.
 */
export function RequireAuth({ children, cap }: Props) {
  const { t } = useTranslation();
  const status = useAuthStore((state) => state.status);
  const user = useAuthStore((state) => state.user);
  const eulaRequired = useAuthStore((state) => state.eulaRequired);
  const location = useLocation();

  if (status !== "ready") {
    return <p className="p-6 text-sm text-muted">{t("common.loading")}</p>;
  }
  if (!user) {
    const next = encodeURIComponent(`${location.pathname}${location.search}`);
    return <Navigate to={`/login?next=${next}`} replace />;
  }
  if (eulaRequired && location.pathname !== "/eula") {
    return <Navigate to="/eula" replace />;
  }
  if (cap && !user.capabilities.includes(cap)) {
    return <Navigate to="/app/dashboard" replace />;
  }
  return children;
}
