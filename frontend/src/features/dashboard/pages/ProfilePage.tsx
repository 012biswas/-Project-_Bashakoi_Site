import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { useTranslation } from "react-i18next";

import { client } from "@/api/client";
import type { components } from "@/api/schema";
import { Button } from "@/shared/ui/Button";
import { Input } from "@/shared/ui/Input";
import { Select } from "@/shared/ui/Select";

type ProfileForm = components["schemas"]["ProfileUpdate"];

export function ProfilePage() {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [saved, setSaved] = useState(false);

  const query = useQuery({
    queryKey: ["me", "profile"],
    queryFn: async () => {
      const { data, error } = await client.GET("/me/profile");
      if (!data) throw new Error(String(error ?? "Failed to load profile"));
      return data;
    },
  });

  const form = useForm<ProfileForm>();

  useEffect(() => {
    if (query.data) {
      form.reset({
        full_name: query.data.full_name,
        display_name: query.data.display_name ?? "",
        phone: query.data.phone ?? "",
        bio: query.data.bio ?? "",
        gender: query.data.gender ?? "undisclosed",
        occupation: query.data.occupation ?? undefined,
        household_type: query.data.household_type ?? undefined,
        household_size: query.data.household_size ?? undefined,
        provider_type: query.data.provider_type ?? "owner",
      });
    }
  }, [query.data, form]);

  const mutation = useMutation({
    mutationFn: async (values: ProfileForm) => {
      const { data, error } = await client.PATCH("/me/profile", { body: values });
      if (!data) throw new Error(String(error ?? "Failed to save"));
      return data;
    },
    onSuccess: () => {
      setSaved(true);
      void qc.invalidateQueries({ queryKey: ["me", "profile"] });
    },
  });

  if (query.isPending) return <p className="p-6 text-sm">{t("common.loading")}</p>;
  const role = query.data?.role;

  return (
    <section className="mx-auto max-w-md p-6">
      <h1 className="text-xl font-semibold">{t("profile.title")}</h1>
      <form
        className="mt-4 flex flex-col gap-3"
        onSubmit={form.handleSubmit((values) => {
          setSaved(false);
          mutation.mutate(values);
        })}
      >
        <label className="text-sm">
          {t("auth.fullName")}
          <Input required {...form.register("full_name")} />
        </label>
        <label className="text-sm">
          Display name
          <Input {...form.register("display_name")} />
        </label>
        <label className="text-sm">
          Phone (BD)
          <Input placeholder="017XXXXXXXX" {...form.register("phone")} />
        </label>
        <label className="text-sm">
          Bio
          <Input {...form.register("bio")} />
        </label>

        {role === "tenant" ? (
          <>
            <label className="text-sm">
              Gender
              <Select {...form.register("gender")}>
                <option value="undisclosed">Undisclosed</option>
                <option value="male">Male</option>
                <option value="female">Female</option>
                <option value="other">Other</option>
              </Select>
            </label>
            <label className="text-sm">
              Household type
              <Select {...form.register("household_type")}>
                <option value="">Not set</option>
                <option value="bachelor">Bachelor</option>
                <option value="family">Family</option>
                <option value="couple">Couple</option>
              </Select>
            </label>
          </>
        ) : null}

        {role === "host" ? (
          <label className="text-sm">
            Provider type
            <Select {...form.register("provider_type")}>
              <option value="owner">Owner</option>
              <option value="manager">Manager</option>
              <option value="authorized_representative">Authorized representative</option>
            </Select>
          </label>
        ) : null}

        {mutation.isError ? (
          <p className="text-sm text-danger">{mutation.error.message}</p>
        ) : null}
        {saved ? <p className="text-sm">{t("common.saved")}</p> : null}

        <Button type="submit" disabled={mutation.isPending}>
          {t("common.save")}
        </Button>
      </form>
    </section>
  );
}
