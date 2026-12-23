import { useForm } from "react-hook-form";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";

import { ApiError, signup } from "@/features/auth/api";
import { RolePicker } from "@/features/auth/components/RolePicker";
import { applyAuthResponse, useEula } from "@/features/auth/hooks";
import { applyServerErrors } from "@/shared/lib/applyServerErrors";
import { Button } from "@/shared/ui/Button";
import { Checkbox } from "@/shared/ui/Checkbox";
import { Field } from "@/shared/ui/Field";
import { Input } from "@/shared/ui/Input";

type SignupForm = {
  email: string;
  password: string;
  full_name: string;
  role: "tenant" | "host";
  accept: boolean;
};

export function SignupPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const eula = useEula();
  const form = useForm<SignupForm>({
    defaultValues: { email: "", password: "", full_name: "", role: "tenant", accept: false },
  });
  const { errors, isSubmitting } = form.formState;

  async function onSubmit({ accept: _accept, ...values }: SignupForm) {
    try {
      // Without a published version the server records nothing and asks again after sign-in.
      const session = await signup({ ...values, eula_version: eula.data?.version });
      if (applyAuthResponse(session)) navigate("/app/dashboard");
    } catch (err) {
      if (err instanceof ApiError) applyServerErrors(form.setError, err);
    }
  }

  return (
    <>
      <h1 className="text-2xl">{t("auth.signup")}</h1>
      <form className="mt-6 flex flex-col gap-4" onSubmit={form.handleSubmit(onSubmit)}>
        <RolePicker field={form.register("role")} />
        <Field label={t("auth.fullName")} error={errors.full_name?.message}>
          <Input required autoComplete="name" {...form.register("full_name")} />
        </Field>
        <Field label={t("auth.email")} error={errors.email?.message}>
          <Input type="email" required autoComplete="email" {...form.register("email")} />
        </Field>
        <Field label={t("auth.password")} error={errors.password?.message}>
          <Input type="password" required minLength={6} autoComplete="new-password" {...form.register("password")} />
        </Field>
        <Checkbox required label={t("auth.acceptTerms")} {...form.register("accept")} />
        {errors.root?.message ? <p className="text-sm text-danger">{errors.root.message}</p> : null}
        <Button type="submit" size="lg" disabled={isSubmitting}>
          {t("auth.signup")}
        </Button>
      </form>
      <p className="mt-4 text-sm text-muted">
        {t("auth.haveAccount")}{" "}
        <Link to="/login" className="text-primary underline">
          {t("auth.login")}
        </Link>
      </p>
    </>
  );
}
