import { CheckCircle2, ShieldCheck } from "lucide-react";
import { useTranslation } from "react-i18next";

import { LuxuryCard } from "../components/ui/LuxuryCard";
import { useAuth } from "../hooks/useAuth";
import { formatTimestamp } from "../i18n/formatters";
import type { SupportedLocale } from "../lib/types";

export function SettingsPage() {
  const { t, i18n } = useTranslation();
  const { user } = useAuth();
  const locale: SupportedLocale = i18n.language === "fa" ? "fa" : "en";

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-100">{t("settings.title")}</h1>
        <p className="mt-1 text-xs text-slate-400">{t("settings.subtitle")}</p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <LuxuryCard className="space-y-3 text-xs">
          <div className="flex items-center gap-2 text-gold-400">
            <ShieldCheck className="h-4 w-4" />
            <h3 className="text-sm font-semibold text-slate-100">{t("settings.profileCard")}</h3>
          </div>

          {user ? (
            <div className="space-y-2.5 pt-2">
              <div className="flex justify-between border-b border-white/[0.05] pb-2">
                <span className="text-slate-400">{t("auth.username")}</span>
                <span dir="ltr" className="font-mono text-slate-100">
                  {user.username}
                </span>
              </div>
              <div className="flex justify-between border-b border-white/[0.05] pb-2">
                <span className="text-slate-400">{t("settings.email")}</span>
                <span dir="ltr" className="font-mono text-slate-100">
                  {user.email}
                </span>
              </div>
              <div className="flex justify-between border-b border-white/[0.05] pb-2">
                <span className="text-slate-400">{t("settings.role")}</span>
                <span className="rounded bg-gold-500/15 px-2 py-0.5 font-mono uppercase text-gold-400">
                  {user.role}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">{t("settings.calendarPreview")}</span>
                <span className="font-mono text-emerald-300">
                  {formatTimestamp(new Date(), locale)}
                </span>
              </div>
            </div>
          ) : null}
        </LuxuryCard>

        <LuxuryCard className="space-y-3 text-xs">
          <h3 className="text-sm font-semibold text-slate-100">
            {t("settings.securityInvariants")}
          </h3>
          <ul className="space-y-2.5 pt-2 text-slate-300">
            <li className="flex items-start gap-2">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-cyber-emerald" />
              <span>{t("settings.invCookies")}</span>
            </li>
            <li className="flex items-start gap-2">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-cyber-emerald" />
              <span>{t("settings.invCsrf")}</span>
            </li>
            <li className="flex items-start gap-2">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-cyber-emerald" />
              <span>{t("settings.invZeroLog")}</span>
            </li>
          </ul>
        </LuxuryCard>
      </div>
    </div>
  );
}
