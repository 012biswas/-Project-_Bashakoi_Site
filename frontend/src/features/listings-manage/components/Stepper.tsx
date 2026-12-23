import { useTranslation } from "react-i18next";

import { STEPS } from "@/features/listings-manage/components/formModel";
import { cn } from "@/shared/lib/cn";

export function Stepper({ current, onSelect }: { current: number; onSelect: (index: number) => void }) {
  const { t } = useTranslation();
  return (
    <ol className="mb-6 grid grid-cols-4 gap-2">
      {STEPS.map((step, index) => (
        <li key={step}>
          <button
            type="button"
            aria-current={index === current ? "step" : undefined}
            className={cn(
              "w-full border-t-4 pt-2 text-left text-sm",
              index <= current ? "border-primary" : "border-border",
              index === current ? "text-foreground" : "text-muted",
            )}
            onClick={() => onSelect(index)}
          >
            {index + 1}. {t(`form.step.${step}`)}
          </button>
        </li>
      ))}
    </ol>
  );
}
