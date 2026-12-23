import { useTranslation } from "react-i18next";

/** Numbers come straight from GET /me/dashboard; only the first few are shown. */
export function CountStrip({ counts }: { counts: Record<string, number> }) {
  const { t } = useTranslation();
  return (
    <dl className="mb-6 grid grid-cols-2 gap-3 md:grid-cols-4">
      {Object.entries(counts)
        .slice(0, 4)
        .map(([key, value]) => (
          <div key={key} className="rounded-row border border-border bg-card p-4">
            <dd className="text-3xl text-primary">{value}</dd>
            <dt className="text-sm text-muted">{t(`dashboard.count.${key}`, { defaultValue: key })}</dt>
          </div>
        ))}
    </dl>
  );
}
