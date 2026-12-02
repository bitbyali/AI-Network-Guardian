import { Cpu, ShieldCheck, Sparkles } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import { LuxuryCard } from "../components/ui/LuxuryCard";
import { useAuth } from "../hooks/useAuth";
import {
  useAnomaliesList,
  useServerModelStatus,
  useTrainServerModel,
} from "../hooks/usePhase2";
import { useServersList } from "../hooks/useServers";
import { formatTimestamp } from "../i18n/formatters";
import { ApiError } from "../lib/api";
import type { SeverityLevel, SupportedLocale } from "../lib/types";

const SEV_BADGE: Record<SeverityLevel, string> = {
  critical: "border-rose-500/35 bg-rose-500/15 text-rose-300",
  warning: "border-amber-500/35 bg-amber-500/15 text-amber-300",
  info: "border-sky-500/35 bg-sky-500/15 text-sky-300",
};

export function AnomaliesPage() {
  const { t, i18n } = useTranslation();
  const locale: SupportedLocale = i18n.language === "fa" ? "fa" : "en";
  const { isOperatorOrAdmin } = useAuth();

  const { data: servers = [] } = useServersList();
  const [selectedServerId, setSelectedServerId] = useState<string>("");
  const [severity, setSeverity] = useState<SeverityLevel | "">("");
  const [trainMsg, setTrainMsg] = useState<string | null>(null);

  const modelTargetId = selectedServerId || servers[0]?.id;
  const { data: modelStatus } = useServerModelStatus(modelTargetId);
  const { data: anomalies = [] } = useAnomaliesList(
    selectedServerId || undefined,
    severity,
  );
  const trainMutation = useTrainServerModel();

  const handleTrain = async () => {
    if (!modelTargetId) return;
    setTrainMsg(null);
    try {
      await trainMutation.mutateAsync(modelTargetId);
      setTrainMsg(t("anomalies.trainingQueued"));
    } catch (err) {
      setTrainMsg(err instanceof ApiError ? err.detail : "Failed to queue training");
    }
  };

  const serverNameById = new Map(servers.map((s) => [s.id, `${s.display_name} (${s.slug})`]));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-100">{t("anomalies.title")}</h1>
          <p className="mt-1 text-xs text-slate-400">{t("anomalies.subtitle")}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 text-xs">
          <select
            value={selectedServerId}
            onChange={(e) => setSelectedServerId(e.target.value)}
            className="rounded-xl border border-white/10 bg-obsidian-900 px-3 py-2 text-slate-100"
          >
            <option value="">{t("anomalies.allNodes")}</option>
            {servers.map((s) => (
              <option key={s.id} value={s.id}>
                {s.display_name} ({s.slug})
              </option>
            ))}
          </select>

          <select
            value={severity}
            onChange={(e) => setSeverity(e.target.value as SeverityLevel | "")}
            className="rounded-xl border border-white/10 bg-obsidian-900 px-3 py-2 text-slate-100"
          >
            <option value="">{t("anomalies.allSeverities")}</option>
            <option value="critical">Critical</option>
            <option value="warning">Warning</option>
            <option value="info">Info</option>
          </select>
        </div>
      </div>

      {modelStatus ? (
        <LuxuryCard className="flex flex-wrap items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2.5">
              <Cpu className="h-4 w-4 text-gold-400" />
              <span className="text-xs text-slate-400">{t("anomalies.detectorMode")}:</span>
              <span className="rounded-lg border border-gold-400/35 bg-gold-500/10 px-2.5 py-0.5 text-xs font-semibold text-gold-400">
                {modelStatus.detector_mode === "isolation_forest"
                  ? t("anomalies.modeIsolationForest")
                  : t("anomalies.modeColdStart")}
              </span>
              <span dir="ltr" className="font-mono text-xs text-slate-400">
                {t("anomalies.samplesProgress")}: {modelStatus.available_samples} /{" "}
                {modelStatus.min_train_samples}
              </span>
            </div>

            {modelStatus.active_model ? (
              <p className="flex items-center gap-1.5 font-mono text-[11px] text-emerald-300" dir="ltr">
                <ShieldCheck className="h-3.5 w-3.5" />
                {modelStatus.active_model.version} · SHA-256{" "}
                {modelStatus.active_model.sha256_checksum.slice(0, 16)}…
              </p>
            ) : null}

            {trainMsg ? <p className="text-xs text-sky-300">{trainMsg}</p> : null}
          </div>

          {isOperatorOrAdmin ? (
            <button
              type="button"
              disabled={!modelStatus.ready_for_training || trainMutation.isPending}
              onClick={() => void handleTrain()}
              className="inline-flex items-center gap-2 rounded-xl bg-gold-500 px-4 py-2 text-xs font-semibold text-obsidian-950 transition hover:bg-gold-400 disabled:opacity-50"
            >
              <Sparkles className="h-3.5 w-3.5" />
              {t("anomalies.trainBtn")}
            </button>
          ) : null}
        </LuxuryCard>
      ) : null}

      {anomalies.length === 0 ? (
        <LuxuryCard>
          <p className="text-xs text-slate-400">{t("anomalies.empty")}</p>
        </LuxuryCard>
      ) : (
        <div className="space-y-4">
          {anomalies.map((anom) => {
            const topFeatures = Object.entries(anom.feature_attributions)
              .filter(([, v]) => v.weight > 0.01)
              .sort((a, b) => b[1].weight - a[1].weight)
              .slice(0, 5);

            return (
              <LuxuryCard key={anom.id} className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex flex-wrap items-center gap-2.5">
                    <span
                      className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold uppercase ${SEV_BADGE[anom.severity]}`}
                    >
                      {anom.severity}
                    </span>
                    <span className="text-sm font-semibold text-slate-100">
                      {serverNameById.get(anom.server_id) ?? anom.server_id.slice(0, 8)}
                    </span>
                    <span dir="ltr" className="rounded bg-white/[0.06] px-2 py-0.5 font-mono text-[11px] text-slate-300">
                      {anom.detector_type}
                    </span>
                  </div>

                  <div className="flex items-center gap-3 font-mono text-xs text-slate-400">
                    <span dir="ltr">
                      {t("anomalies.score")}:{" "}
                      <strong className="text-gold-400">{anom.anomaly_score.toFixed(2)}</strong>
                    </span>
                    <span>{formatTimestamp(anom.detected_at, locale)}</span>
                  </div>
                </div>

                <div className="flex flex-wrap gap-2">
                  {anom.reason_codes.map((code) => (
                    <span
                      key={code}
                      className="rounded-lg border border-gold-400/30 bg-gold-500/10 px-2.5 py-1 text-xs font-medium text-gold-400"
                    >
                      {t(`reasons.${code}`, { defaultValue: code })}
                    </span>
                  ))}
                </div>

                {topFeatures.length > 0 ? (
                  <div className="rounded-xl border border-white/[0.06] bg-obsidian-950/75 p-4">
                    <p className="mb-3 text-xs font-medium text-slate-300">
                      {t("anomalies.attributionTitle")}
                    </p>
                    <div className="space-y-2.5">
                      {topFeatures.map(([feat, stats]) => {
                        const pct = Math.min(100, Math.round(stats.weight * 100));
                        return (
                          <div key={feat} className="space-y-1 text-xs">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <code dir="ltr" className="font-mono text-sky-300">
                                {feat}
                              </code>
                              <span dir="ltr" className="font-mono text-[11px] tabular-nums text-slate-400">
                                {t("anomalies.observed")}: {stats.observed} |{" "}
                                {t("anomalies.baseline")}: {stats.baseline_median} | z=
                                {stats.z_score} ({pct}%)
                              </span>
                            </div>
                            <div dir="ltr" className="h-1.5 w-full overflow-hidden rounded-full bg-white/[0.07]">
                              <div
                                className="h-full rounded-full bg-gold-400"
                                style={{ width: `${pct}%` }}
                              />
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                ) : null}
              </LuxuryCard>
            );
          })}
        </div>
      )}
    </div>
  );
}
