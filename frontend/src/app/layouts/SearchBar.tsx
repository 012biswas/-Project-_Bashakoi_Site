import { Search } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { useLocation, useNavigate, useSearchParams } from "react-router-dom";

import { Button } from "@/shared/ui/Button";
import { Input } from "@/shared/ui/Input";

/** The search bar at the top of the main panel; writes `q` into the Browse URL. */
export function SearchBar() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [params] = useSearchParams();
  const onBrowse = pathname === "/app/browse";
  const current = onBrowse ? (params.get("q") ?? "") : "";
  const [draft, setDraft] = useState<string | null>(null);

  function submit(event: FormEvent) {
    event.preventDefault();
    const next = new URLSearchParams(onBrowse ? params : undefined);
    const value = (draft ?? current).trim();
    if (value) next.set("q", value);
    else next.delete("q");
    setDraft(null);
    navigate(`/app/browse?${next.toString()}`);
  }

  return (
    <form role="search" onSubmit={submit} className="flex flex-1">
      <Input
        type="search"
        aria-label={t("search.label")}
        placeholder={t("search.placeholder")}
        value={draft ?? current}
        onChange={(e) => setDraft(e.target.value)}
      />
      <Button type="submit" size="icon" aria-label={t("search.label")}>
        <Search aria-hidden className="h-4 w-4" />
      </Button>
    </form>
  );
}
