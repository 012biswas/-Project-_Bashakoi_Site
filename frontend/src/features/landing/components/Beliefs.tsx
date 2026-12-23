import { useTranslation } from "react-i18next";

import { Panel } from "@/shared/ui/Panel";

const POINTS = ["structure", "analysis"] as const;

export function Beliefs() {
  const { t } = useTranslation();
  return (
    <Panel className="grid gap-6 bg-card p-6 md:grid-cols-2 md:p-10">
      <div>
        <h2 className="text-2xl">{t("landing.belief.title")}</h2>
        <p className="mt-3 text-muted">{t("landing.belief.body")}</p>
      </div>
      <ul className="flex flex-col gap-4">
        {POINTS.map((point) => (
          <li key={point} className="border-l-4 border-primary pl-4">
            <p>{t(`landing.belief.${point}.title`)}</p>
            <p className="mt-1 text-sm text-muted">{t(`landing.belief.${point}.body`)}</p>
          </li>
        ))}
      </ul>
    </Panel>
  );
}
