import { useForm } from "react-hook-form";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useSearchParams } from "react-router-dom";

import { ApiError, login } from "@/features/auth/api";
import { applyServerErrors } from "@/shared/lib/applyServerErrors";
import { applyAuthResponse } from "@/features/auth/hooks";
import { Button } from "@/shared/ui/Button";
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

  async function onSubmit(values: LoginForm) {
    try {
      const session = await login(values);
      if (applyAuthResponse(session)) {
        navigate(nextPath(params.get("next")));
      } else if (session.mfa_required) {
        // The two-factor code screen is a UI decision still to be made (see useVerifyMfa).
        form.setError("root", { message: "Two-factor code required" });
      }
    } catch (err) {
      if (err instanceof ApiError) {
        applyServerErrors(form.setError, err);
      }
    }
  }

  return (
    <section className="mx-auto max-w-sm px-4 py-10">
      <h1 className="text-xl font-semibold">{t("auth.login")}</h1>
      <form className="mt-6 flex flex-col gap-3" onSubmit={form.handleSubmit(onSubmit)}>
        <label className="text-sm">
          {t("auth.email")}
          <Input type="email" required autoComplete="email" {...form.register("email")} />
        </label>
        <label className="text-sm">
          {t("auth.password")}
          <Input type="password" required autoComplete="current-password" {...form.register("password")} />
        </label>
        {form.formState.errors.root?.message ? (
          <p className="text-sm text-danger">{form.formState.errors.root.message}</p>
        ) : null}
        <Button type="submit" disabled={form.formState.isSubmitting}>
          {t("auth.login")}
        </Button>
      </form>
      <p className="mt-4 text-sm">
        <Link to="/signup">{t("auth.signup")}</Link>
      </p>
    </section>
  );
}
