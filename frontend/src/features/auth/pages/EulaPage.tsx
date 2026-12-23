import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";

import { useAcceptEula, useEula } from "@/features/auth/hooks";
import { LoadingBoundary } from "@/shared/components/LoadingBoundary";
import { useAuthStore } from "@/shared/stores/authStore";
import { Button } from "@/shared/ui/Button";
import { Skeleton } from "@/shared/ui/Skeleton";

export function EulaPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const query = useEula();
  const accept = useAcceptEula();
  const signedIn = useAuthStore((s) => s.user !== null);

  return (
    <>
      <h1 className="mb-4 text-2xl">{t("auth.terms")}</h1>
      <LoadingBoundary query={query} skeleton={<Skeleton className="h-24 w-full" />}>
        {() =>
          query.data ? (
            <div className="flex flex-col gap-4 text-sm">
              <a href={query.data.document_url} target="_blank" rel="noreferrer" className="text-primary underline">
                {t("auth.readTerms", { version: query.data.version })}
              </a>
              {signedIn ? (
                <Button
                  disabled={accept.isPending}
                  onClick={() => accept.mutate(query.data.version, { onSuccess: () => navigate("/app/dashboard") })}
                >
                  {t("auth.acceptTerms")}
                </Button>
              ) : null}
              {accept.isError ? <p className="text-danger">{accept.error.message}</p> : null}
            </div>
          ) : null
        }
      </LoadingBoundary>
    </>
  );
}
