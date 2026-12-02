import { Download, ShieldCheck } from "lucide-react";
import { useTranslation } from "react-i18next";

import { LuxuryCard } from "../components/ui/LuxuryCard";
import { useReportsSummary } from "../hooks/usePhase2";
import { formatTimestamp } from "../i18n/formatters";
import type { SupportedLocale } from "../lib/types";

export function ReportsPage() {
  const { t, i18n } = useTranslation();
  const locale: SupportedLocale = i18n.language === "fa" ? "fa" : "en";
  const { data: report } = useReportsSummary();

  const triggerDownload = (url: string) => {
    window.open(url, "_blank", "noopener,noreferrer");
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-100">{t("reports.title")}</h1>
          <p className="mt-1 text-xs text-slate-400">{t("reports.subtitle")}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <button
            type="button"
            onClick={() =>
              triggerDownload("/api/v1/reports/export?scope=alerts&format=csv&limit=1000")
            }
            className="inline-flex items-center gap-1.5 rounded-xl border border-gold-400/35 bg-gold-500/15 px-3.5 py-2 font-medium text-gold-400 hover:bg-gold-500/25"
          >
            <Download className="h-3.5 w-3.5" />
            {t("reports.exportAlertsCsv")}
          </button>

          <button
            type="button"
            onClick={() =>
              triggerDownload("/api/v1/reports/export?scope=anomalies&format=json&limit=1000")
            }
            className="inline-flex items-center gap-1.5 rounded-xl border border-white/10 bg-obsidian-900 px-3.5 py-2 font-medium text-slate-200 hover:border-gold-400/40"
          >
            <Download className="h-3.5 w-3.5" />
            {t("reports.exportAnomaliesJson")}
          </button>

          <button
            type="button"
            onClick={() =>
              triggerDownload("/api/v1/reports/export?scope=servers&format=csv&limit=1000")
            }
            className="inline-flex items-center gap-1.5 rounded-xl border border-white/10 bg-obsidian-900 px-3.5 py-2 font-medium text-slate-200 hover:border-gold-400/40"
          >
            <Download className="h-3.5 w-3.5" />
            {t("reports.exportServersCsv")}
          </button>
        </div>
      </div>

      {report ? (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <LuxuryCard>
              <p className="text-xs text-slate-400">{t("overview.totalNodes")}</p>
              <p dir="ltr" className="mt-2 font-mono text-2xl font-bold text-slate-100">
                {report.online_servers} / {report.total_servers}
              </p>
            </LuxuryCard>

            <LuxuryCard>
              <p className="text-xs text-slate-400">{t("reports.openIncidents")}</p>
              <p dir="ltr" className="mt-2 font-mono text-2xl font-bold text-amber-300">
                {report.open_alerts}
              </p>
            </LuxuryCard>

            <LuxuryCard>
              <p className="text-xs text-slate-400">{t("reports.criticalIncidents")}</p>
              <p dir="ltr" className="mt-2 font-mono text-2xl font-bold text-rose-300">
                {report.critical_open_alerts}
              </p>
            </LuxuryCard>

            <LuxuryCard>
              <p className="text-xs text-slate-400">{t("reports.anomalies24h")}</p>
              <p dir="ltr" className="mt-2 font-mono text-2xl font-bold text-sky-300">
                {report.anomalies_last_24h}
              </p>
            </LuxuryCard>
          </div>

          {Object.keys(report.reason_code_counts).length > 0 ? (
            <LuxuryCard>
              <h3 className="mb-3 text-sm font-semibold text-slate-100">
                {t("reports.reasonBreakdown")}
              </h3>
              <div className="flex flex-wrap gap-2.5">
                {Object.entries(report.reason_code_counts).map(([code, count]) => (
                  <div
                    key={code}
                    className="flex items-center gap-2 rounded-xl border border-white/10 bg-obsidian-950 px-3 py-1.5 text-xs"
                  >
                    <span className="text-slate-200">
                      {t(`reasons.${code}`, { defaultValue: code })}
                    </span>
                    <span dir="ltr" className="font-mono font-semibold text-gold-400">
                      ×{count}
                    </span>
                  </div>
                ))}
              </div>
            </LuxuryCard>
          ) : null}

          {report.recent_audit_logs.length > 0 ? (
            <LuxuryCard className="overflow-x-auto p-0">
              <div className="flex items-center gap-2 border-b border-white/[0.06] px-5 py-4">
                <ShieldCheck className="h-4 w-4 text-gold-400" />
                <h3 className="text-sm font-semibold text-slate-100">
                  {t("reports.auditTitle")}
                </h3>
              </div>
              <table className="w-full text-start text-xs">
                <thead>
                  <tr className="border-b border-white/[0.06] text-slate-400">
                    <th className="px-5 py-3 text-start font-medium">{t("reports.colTime")}</th>
                    <th className="px-5 py-3 text-start font-medium">{t("reports.colAction")}</th>
                    <th className="px-5 py-3 text-start font-medium">{t("reports.colRole")}</th>
                    <th className="px-5 py-3 text-start font-medium">{t("reports.colTarget")}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/[0.05]">
                  {report.recent_audit_logs.map((entry) => (
                    <tr key={entry.id} className="hover:bg-white/[0.02]">
                      <td className="px-5 py-3 font-mono text-slate-400">
                        {formatTimestamp(entry.occurred_at, locale)}
                      </td>
                      <td className="px-5 py-3 font-mono text-emerald-300">{entry.action}</td>
                      <td className="px-5 py-3 font-mono uppercase text-gold-400">
                        {entry.actor_role ?? "system"}
                      </td>
                      <td dir="ltr" className="px-5 py-3 font-mono text-slate-300">
                        {entry.target_type}:{entry.target_id ?? "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </LuxuryCard>
          ) : null}
        </>
      ) : null}
    </div>
  );
}
