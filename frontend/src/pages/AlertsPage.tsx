import { Check, CheckCheck, ShieldAlert } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import { LuxuryCard } from "../components/ui/LuxuryCard";
import { useAuth } from "../hooks/useAuth";
import {
  useAcknowledgeAlert,
  useAlertsList,
  useResolveAlert,
} from "../hooks/usePhase2";
import { useServersList } from "../hooks/useServers";
import { formatTimestamp } from "../i18n/formatters";
import type { AlertStatus, SeverityLevel, SupportedLocale } from "../lib/types";

const SEV_CLASSES: Record<SeverityLevel, string> = {
  critical: "border-rose-500/40 bg-rose-500/15 text-rose-300",
  warning: "border-amber-500/40 bg-amber-500/15 text-amber-300",
  info: "border-sky-500/40 bg-sky-500/15 text-sky-300",
};

export function AlertsPage() {
  const { t, i18n } = useTranslation();
  const locale: SupportedLocale = i18n.language === "fa" ? "fa" : "en";
  const { isOperatorOrAdmin } = useAuth();

  const [statusFilter, setStatusFilter] = useState<AlertStatus | "">("");
  const { data: servers = [] } = useServersList();
  const { data: alerts = [] } = useAlertsList(statusFilter);
  const ackMutation = useAcknowledgeAlert();
  const resolveMutation = useResolveAlert();

  const serverMap = new Map(servers.map((s) => [s.id, s]));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-100">{t("alerts.title")}</h1>
          <p className="mt-1 text-xs text-slate-400">{t("alerts.subtitle")}</p>
        </div>

        <div className="flex items-center gap-1 rounded-xl border border-white/10 bg-obsidian-900 p-1 text-xs">
          {(
            [
              ["", t("alerts.filterAll")],
              ["open", t("alerts.open")],
              ["acknowledged", t("alerts.acknowledged")],
              ["resolved", t("alerts.resolved")],
            ] as const
          ).map(([val, label]) => (
            <button
              key={val}
              type="button"
              onClick={() => setStatusFilter(val)}
              className={`rounded-lg px-3 py-1.5 font-medium transition ${
                statusFilter === val
                  ? "bg-gold-500 text-obsidian-950"
                  : "text-slate-300 hover:bg-white/5"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {alerts.length === 0 ? (
        <LuxuryCard>
          <p className="text-xs text-slate-400">{t("alerts.empty")}</p>
        </LuxuryCard>
      ) : (
        <div className="space-y-3.5">
          {alerts.map((alert) => {
            const srv = serverMap.get(alert.server_id);
            return (
              <LuxuryCard key={alert.id} className="space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex flex-wrap items-center gap-2.5">
                    <ShieldAlert className="h-4 w-4 text-rose-400" />
                    <span
                      className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold uppercase ${SEV_CLASSES[alert.severity]}`}
                    >
                      {alert.severity}
                    </span>
                    <span className="rounded-md border border-white/10 bg-white/[0.04] px-2 py-0.5 text-[11px] text-slate-300">
                      {t(`alerts.${alert.status}`)}
                    </span>
                    <span className="text-sm font-semibold text-slate-100">
                      {srv ? `${srv.display_name} (${srv.slug})` : alert.server_id.slice(0, 8)}
                    </span>
                    <span
                      dir="ltr"
                      className="rounded-full border border-gold-400/30 bg-gold-500/10 px-2.5 py-0.5 font-mono text-[11px] text-gold-400"
                    >
                      ×{alert.occurrence_count} {t("alerts.occurrences")}
                    </span>
                  </div>

                  <span className="font-mono text-xs text-slate-400">
                    {formatTimestamp(alert.last_triggered_at, locale)}
                  </span>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex flex-wrap gap-2">
                    {alert.reason_codes.map((code) => (
                      <span
                        key={code}
                        className="rounded-lg border border-white/10 bg-obsidian-950 px-2.5 py-1 text-xs text-slate-200"
                      >
                        {t(`reasons.${code}`, { defaultValue: code })}
                      </span>
                    ))}
                  </div>

                  {isOperatorOrAdmin && alert.status !== "resolved" ? (
                    <div className="flex items-center gap-2">
                      {alert.status === "open" ? (
                        <button
                          type="button"
                          onClick={() => void ackMutation.mutateAsync(alert.id)}
                          className="inline-flex items-center gap-1.5 rounded-xl border border-amber-400/35 bg-amber-500/10 px-3 py-1.5 text-xs font-medium text-amber-300 hover:bg-amber-500/20"
                        >
                          <Check className="h-3.5 w-3.5" />
                          {t("alerts.ackBtn")}
                        </button>
                      ) : null}
                      <button
                        type="button"
                        onClick={() => void resolveMutation.mutateAsync(alert.id)}
                        className="inline-flex items-center gap-1.5 rounded-xl border border-emerald-400/35 bg-emerald-500/10 px-3 py-1.5 text-xs font-medium text-emerald-300 hover:bg-emerald-500/20"
                      >
                        <CheckCheck className="h-3.5 w-3.5" />
                        {t("alerts.resolveBtn")}
                      </button>
                    </div>
                  ) : null}
                </div>
              </LuxuryCard>
            );
          })}
        </div>
      )}
    </div>
  );
}
