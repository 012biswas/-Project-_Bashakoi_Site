import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";

import { client } from "@/api/client";
import { useAuthStore } from "@/shared/stores/authStore";
import { Button } from "@/shared/ui/Button";
import { Input } from "@/shared/ui/Input";
import { Select } from "@/shared/ui/Select";

type NewListingForm = {
  title: string;
  description: string;
  monthly_rent: number;
  type_id: number;
  area_id: string;
  address_line: string;
  bedrooms: number;
  bathrooms: number;
  size_sqft: string;
  publishNow: boolean;
};

export function NewListingPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const token = useAuthStore((s) => s.token);
  const [file, setFile] = useState<File | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const refQuery = useQuery({
    queryKey: ["meta", "reference"],
    queryFn: async () => {
      const { data, error } = await client.GET("/meta/reference");
      if (!data) throw new Error(String(error ?? "Failed to load reference data"));
      return data;
    },
  });

  const form = useForm<NewListingForm>({
    defaultValues: {
      title: "",
      description: "",
      monthly_rent: 15000,
      type_id: 1,
      area_id: "",
      address_line: "",
      bedrooms: 2,
      bathrooms: 1,
      size_sqft: "",
      publishNow: true,
    },
  });

  async function onSubmit(values: NewListingForm) {
    setErrorMsg(null);
    const { data, error } = await client.POST("/listings", {
      body: {
        title: values.title,
        description: values.description || null,
        monthly_rent: Number(values.monthly_rent),
        type_id: Number(values.type_id),
        area_id: values.area_id ? Number(values.area_id) : null,
        address_line: values.address_line,
        bedrooms: Number(values.bedrooms),
        bathrooms: Number(values.bathrooms),
        size_sqft: values.size_sqft ? Number(values.size_sqft) : null,
      },
    });
    if (!data) {
      setErrorMsg(String(error ?? "Failed to create listing"));
      return;
    }

    if (file) {
      const fd = new FormData();
      fd.append("file", file);
      const res = await fetch(`/api/v1/listings/${data.listing_id}/media`, {
        method: "POST",
        headers: token ? { Authorization: `Bearer ${token}` } : undefined,
        body: fd,
      });
      if (!res.ok) {
        setErrorMsg("Listing created, but photo upload failed (check listing-media bucket).");
        return;
      }
    }

    if (values.publishNow) {
      await client.POST("/listings/{listing_id}/state", {
        params: { path: { listing_id: data.listing_id } },
        body: { to: "available" },
      });
    }

    navigate("/app/listings");
  }

  return (
    <section className="mx-auto max-w-md p-6">
      <h1 className="text-xl font-semibold">{t("dashboard.uploadListing")}</h1>
      <form className="mt-4 flex flex-col gap-3" onSubmit={form.handleSubmit(onSubmit)}>
        <label className="text-sm">
          Title
          <Input required minLength={3} {...form.register("title")} />
        </label>
        <label className="text-sm">
          Description
          <Input {...form.register("description")} />
        </label>
        <label className="text-sm">
          Monthly rent (BDT)
          <Input type="number" required min={1} {...form.register("monthly_rent")} />
        </label>
        <label className="text-sm">
          Property type
          <Select {...form.register("type_id")}>
            {(refQuery.data?.property_types ?? []).map((pt) => (
              <option key={pt.type_id} value={pt.type_id}>
                {pt.name}
              </option>
            ))}
          </Select>
        </label>
        <label className="text-sm">
          Area
          <Select {...form.register("area_id")}>
            <option value="">Select area</option>
            {(refQuery.data?.areas ?? []).map((a) => (
              <option key={a.area_id} value={a.area_id}>
                {a.name}
              </option>
            ))}
          </Select>
        </label>
        <label className="text-sm">
          Address
          <Input required minLength={3} {...form.register("address_line")} />
        </label>
        <div className="grid grid-cols-3 gap-2">
          <label className="text-sm">
            Beds
            <Input type="number" min={0} {...form.register("bedrooms")} />
          </label>
          <label className="text-sm">
            Baths
            <Input type="number" min={0} {...form.register("bathrooms")} />
          </label>
          <label className="text-sm">
            Sqft
            <Input type="number" min={1} {...form.register("size_sqft")} />
          </label>
        </div>
        <label className="text-sm">
          Photo (optional, JPEG/PNG/WebP)
          <Input
            type="file"
            accept="image/jpeg,image/png,image/webp"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          />
        </label>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" {...form.register("publishNow")} />
          Publish immediately
        </label>

        {errorMsg ? <p className="text-sm text-danger">{errorMsg}</p> : null}
        <Button type="submit" disabled={form.formState.isSubmitting}>
          {t("common.save")}
        </Button>
      </form>
    </section>
  );
}
