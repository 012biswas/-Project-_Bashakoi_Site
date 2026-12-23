import { useTranslation } from "react-i18next";

import { course, team } from "@/features/landing/team";
import { Panel } from "@/shared/ui/Panel";

export function Team() {
  const { t } = useTranslation();
  return (
    <Panel className="bg-card p-6 md:p-10">
      <h2 className="text-2xl">{t("landing.team.title")}</h2>
      <p className="mt-1 text-sm text-muted">{course}</p>
      <ul className="mt-5 flex flex-wrap gap-3">
        {team.map((member) => (
          <li key={member.name} className="border border-border px-4 py-2">
            {member.name}
          </li>
        ))}
      </ul>
    </Panel>
  );
}
