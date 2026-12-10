import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { useTranslation } from "react-i18next";
import { useNavigate, useParams } from "react-router-dom";

import { client } from "@/api/client";
import { useAuthStore } from "@/shared/stores/authStore";
import { Button } from "@/shared/ui/Button";
import { Input } from "@/shared/ui/Input";
import { Select } from "@/shared/ui/Select";

type EditForm = {
  title: string;
  description: string;
  monthly_rent: number;
  type_id: number;
  area_id: string;
  address_line: string;
  bedrooms: number;
  bathrooms: number;
  size_sqft: string;
  state: "draft" | "available" | "upcoming" | "occupied";
};

export function EditListingPage() {
  const { id } = useParams<{ id: string }>();
  const { t } = useTranslation();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const token = useAuthStore((s) => s.token);
  const [file, setFile] = useState<File | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const refQuery = useQuery({
    queryKey: ["meta", "reference"],
    queryFn: async () => {
      const { data } = await client.GET("/meta/reference");
      return data ?? { areas: [], property_types: [] };
    },
  });

  const listingQuery = useQuery({
    queryKey: ["me", "listing", id],
    enabled: Boolean(id),
    queryFn: async () => {
      const { data, error } = await client.GET("/listings/{listing_id}", {
        params: { path: { listing_id: id! } },
      });
      if (!data) throw new Error(String(error ?? "Listing not found"));
      return data;
    },
  });

  const form = useForm<EditForm>();

  useEffect(() => {
    if (listingQuery.data) {
      const d = listingQuery.data;
      form.reset({
        title: d.title,
        description: d.description ?? "",
        monthly_rent: d.monthly_rent,
        type_id: d.type_id,
        area_id: d.area_id != null ? String(d.area_id) : "",
        address_line: d.address_line,
        bedrooms: d.bedrooms ?? 0,
        bathrooms: d.bathrooms ?? 0,
        size_sqft: d.size_sqft != null ? String(d.size_sqft) : "",
        state: d.state,
      });
    }
  }, [listingQuery.data, form]);

  async function onSubmit(values: EditForm) {
    if (!id) return;
    setErrorMsg(null);
    const { data, error } = await client.PATCH("/listings/{listing_id}", {
      params: { path: { listing_id: id } },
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
      setErrorMsg(String(error ?? "Failed to update listing"));
      return;
    }

    if (values.state !== "draft" && values.state !== listingQuery.data?.state) {
      await client.POST("/listings/{listing_id}/state", {
        params: { path: { listing_id: id } },
        body: { to: values.state },
      });
    }

    if (file) {
      const fd = new FormData();
      fd.append("file", file);
      const res = await fetch(`/api/v1/listings/${id}/media`, {
        method: "POST",
        headers: token ? { Authorization: `Bearer ${token}` } : undefined,
        body: fd,
      });
      if (!res.ok) {
        setErrorMsg("Saved fields, but photo upload failed.");
        return;
      }
    }

    void qc.invalidateQueries({ queryKey: ["me", "listings"] });
    void qc.invalidateQueries({ queryKey: ["me", "listing", id] });
    navigate("/app/listings");
  }

  if (listingQuery.isPending) return <p className="p-6 text-sm">{t("common.loading")}</p>;
  if (listingQuery.isError) return <p className="p-6 text-sm text-danger">Could not load listing</p>;

  return (
    <section className="mx-auto max-w-md p-6">
      <h1 className="text-xl font-semibold">Edit listing</h1>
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
          State
          <Select {...form.register("state")}>
            <option value="draft" disabled>
              Draft
            </option>
            <option value="available">Available</option>
            <option value="upcoming">Upcoming</option>
            <option value="occupied">Occupied</option>
          </Select>
        </label>
        <label className="text-sm">
          Add photo (optional, JPEG/PNG/WebP)
          <Input
            type="file"
            accept="image/jpeg,image/png,image/webp"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          />
        </label>

        {errorMsg ? <p className="text-sm text-danger">{errorMsg}</p> : null}
        <Button type="submit" disabled={form.formState.isSubmitting}>
          {t("common.save")}
        </Button>
      </form>
    </section>
  );
}
