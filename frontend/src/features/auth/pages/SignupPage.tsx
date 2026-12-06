import { useForm } from "react-hook-form";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";

import { ApiError, signup } from "@/features/auth/api";
import { applyServerErrors } from "@/shared/lib/applyServerErrors";
import { useAuthStore } from "@/shared/stores/authStore";
import { Button } from "@/shared/ui/Button";
import { Input } from "@/shared/ui/Input";
import { Select } from "@/shared/ui/Select";

type SignupForm = {
  email: string;
  password: string;
  full_name: string;
  role: "tenant" | "host";
};

export function SignupPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const setSession = useAuthStore((state) => state.setSession);
  const form = useForm<SignupForm>({
    defaultValues: { email: "", password: "", full_name: "", role: "tenant" },
  });

  async function onSubmit(values: SignupForm) {
    try {
      const session = await signup(values);
      setSession(session.access_token, session.user);
      navigate("/app/dashboard");
    } catch (err) {
      if (err instanceof ApiError) {
        applyServerErrors(form.setError, err);
      }
    }
  }

  return (
    <section className="mx-auto max-w-sm px-4 py-10">
      <h1 className="text-xl font-semibold">{t("auth.signup")}</h1>
      <form className="mt-6 flex flex-col gap-3" onSubmit={form.handleSubmit(onSubmit)}>
        <label className="text-sm">
          {t("auth.fullName")}
          <Input required autoComplete="name" {...form.register("full_name")} />
        </label>
        <label className="text-sm">
          {t("auth.email")}
          <Input type="email" required autoComplete="email" {...form.register("email")} />
        </label>
        <label className="text-sm">
          {t("auth.password")}
          <Input type="password" required minLength={6} autoComplete="new-password" {...form.register("password")} />
        </label>
        <label className="text-sm">
          {t("auth.role")}
          <Select {...form.register("role")}>
            <option value="tenant">{t("auth.role.tenant")}</option>
            <option value="host">{t("auth.role.host")}</option>
          </Select>
        </label>
        {form.formState.errors.root?.message ? (
          <p className="text-sm text-danger">{form.formState.errors.root.message}</p>
        ) : null}
        <Button type="submit" disabled={form.formState.isSubmitting}>
          {t("auth.signup")}
        </Button>
      </form>
      <p className="mt-4 text-sm">
        <Link to="/login">{t("auth.login")}</Link>
      </p>
    </section>
  );
}
