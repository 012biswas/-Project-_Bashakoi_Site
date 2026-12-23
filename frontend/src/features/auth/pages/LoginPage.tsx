import { useForm } from "react-hook-form";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useSearchParams } from "react-router-dom";

import { ApiError, login } from "@/features/auth/api";
import { applyAuthResponse } from "@/features/auth/hooks";
import { applyServerErrors } from "@/shared/lib/applyServerErrors";
import { Button } from "@/shared/ui/Button";
import { Field } from "@/shared/ui/Field";
import { Input } from "@/shared/ui/Input";

type LoginForm = {
  email: string;
  password: string;
};

function nextPath(raw: string | null): string {
  if (!raw || !raw.startsWith("/") || raw.startsWith("//")) {
    return "/app/dashboard";
  }
  return raw;
}

export function LoginPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const form = useForm<LoginForm>({ defaultValues: { email: "", password: "" } });
  const { errors, isSubmitting } = form.formState;

  async function onSubmit(values: LoginForm) {
    try {
      const session = await login(values);
      if (applyAuthResponse(session)) {
        navigate(nextPath(params.get("next")));
      } else if (session.mfa_required) {
        // The two-factor code screen is still to be built (see useVerifyMfa).
        form.setError("root", { message: t("auth.mfaRequired") });
      }
    } catch (err) {
      if (err instanceof ApiError) applyServerErrors(form.setError, err);
    }
  }

  return (
    <>
      <h1 className="text-2xl">{t("auth.login")}</h1>
      <form className="mt-6 flex flex-col gap-4" onSubmit={form.handleSubmit(onSubmit)}>
        <Field label={t("auth.email")} error={errors.email?.message}>
          <Input type="email" required autoComplete="email" {...form.register("email")} />
        </Field>
        <Field label={t("auth.password")} error={errors.password?.message}>
          <Input type="password" required autoComplete="current-password" {...form.register("password")} />
        </Field>
        {errors.root?.message ? <p className="text-sm text-danger">{errors.root.message}</p> : null}
        <Button type="submit" size="lg" disabled={isSubmitting}>
          {t("auth.login")}
        </Button>
      </form>
      <p className="mt-4 text-sm text-muted">
        {t("auth.noAccount")}{" "}
        <Link to="/signup" className="text-primary underline">
          {t("auth.signup")}
        </Link>
      </p>
    </>
  );
}
