import { Sparkles } from "lucide-react";
import { useTranslation } from "react-i18next";

import { LuxuryCard } from "../components/ui/LuxuryCard";

export function Phase2ModulePlaceholder({ titleKey }: { titleKey: string }) {
  const { t } = useTranslation();

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-bold text-slate-100">{t(titleKey)}</h1>
      <LuxuryCard className="max-w-2xl space-y-3">
        <div className="inline-flex items-center gap-2 rounded-full border border-gold-400/35 bg-gold-500/10 px-3 py-1 text-xs font-medium text-gold-400">
          <Sparkles className="h-3.5 w-3.5" />
          {t("phase2.scheduled")}
        </div>
        <p className="text-xs leading-relaxed text-slate-300">{t("phase2.description")}</p>
      </LuxuryCard>
    </div>
  );
}
