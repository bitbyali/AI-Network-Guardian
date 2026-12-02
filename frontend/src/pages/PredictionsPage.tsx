import { Clock, TrendingDown, TrendingUp, Minus } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import { TelemetryAreaChart } from "../components/charts/TelemetryAreaChart";
import { LuxuryCard } from "../components/ui/LuxuryCard";
import { useServerPredictions } from "../hooks/usePhase2";
import { useServersList } from "../hooks/useServers";
import { formatBandwidthBps, formatPercent } from "../i18n/formatters";
import type { TrendDirection } from "../lib/types";

const HORIZONS = [30, 60, 180, 360] as const;

function TrendBadge({ trend }: { trend: TrendDirection }) {
  const { t } = useTranslation();
  if (trend === "rising") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-amber-400/35 bg-amber-500/10 px-2 py-0.5 text-[11px] text-amber-300">
        <TrendingUp className="h-3 w-3" />
        {t("predictions.trend_rising")}
      </span>
    );
  }
  if (trend === "falling") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-emerald-400/35 bg-emerald-500/10 px-2 py-0.5 text-[11px] text-emerald-300">
        <TrendingDown className="h-3 w-3" />
        {t("predictions.trend_falling")}
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-full border border-white/10 bg-white/[0.04] px-2 py-0.5 text-[11px] text-slate-300">
      <Minus className="h-3 w-3" />
      {t("predictions.trend_stable")}
    </span>
  );
}

export function PredictionsPage() {
  const { t } = useTranslation();
  const { data: servers = [] } = useServersList();
  const [selectedId, setSelectedId] = useState<string>("");
  const [horizon, setHorizon] = useState<number>(60);

  const activeServerId = selectedId || servers[0]?.id;
  const { data: prediction } = useServerPredictions(activeServerId, horizon);

  const formatMetricVal = (metric: string, val: number) =>
    metric === "total_throughput_bps" ? formatBandwidthBps(val) : formatPercent(val);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-100">{t("predictions.title")}</h1>
          <p className="mt-1 text-xs text-slate-400">{t("predictions.subtitle")}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 text-xs">
          {servers.length > 0 ? (
            <select
              value={activeServerId ?? ""}
              onChange={(e) => setSelectedId(e.target.value)}
              className="rounded-xl border border-white/10 bg-obsidian-900 px-3 py-2 text-slate-100"
            >
              {servers.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.display_name} ({s.slug})
                </option>
              ))}
            </select>
          ) : null}

          <div className="flex items-center gap-1 rounded-xl border border-white/10 bg-obsidian-900 p-1">
            {HORIZONS.map((h) => (
              <button
                key={h}
                type="button"
                dir="ltr"
                onClick={() => setHorizon(h)}
                className={`rounded-lg px-2.5 py-1 font-mono text-xs transition ${
                  horizon === h
                    ? "bg-gold-500 font-semibold text-obsidian-950"
                    : "text-slate-300 hover:bg-white/5"
                }`}
              >
                +{h}m
              </button>
            ))}
          </div>
        </div>
      </div>

      {!prediction || prediction.status === "insufficient_data" ? (
        <LuxuryCard className="space-y-2">
          <div className="flex items-center gap-2 text-gold-400">
            <Clock className="h-4 w-4" />
            <h3 className="text-sm font-semibold">{t("predictions.insufficientTitle")}</h3>
          </div>
          <p className="text-xs text-slate-400">{t("predictions.insufficientDesc")}</p>
          {prediction ? (
            <p dir="ltr" className="font-mono text-xs text-slate-500">
              {prediction.observed_buckets} / {prediction.min_required_buckets} buckets
            </p>
          ) : null}
        </LuxuryCard>
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
            {prediction.summaries.slice(0, 4).map((item) => (
              <LuxuryCard key={item.metric} className="space-y-2.5">
                <div className="flex items-center justify-between gap-2">
                  <code dir="ltr" className="font-mono text-xs text-sky-300">
                    {item.metric}
                  </code>
                  <TrendBadge trend={item.trend} />
                </div>

                <div dir="ltr" className="flex items-baseline justify-between font-mono tabular-nums">
                  <div>
                    <p className="text-[10px] text-slate-500">{t("predictions.current")}</p>
                    <p className="text-base font-bold text-slate-100">
                      {formatMetricVal(item.metric, item.current_value)}
                    </p>
                  </div>
                  <div className="text-end">
                    <p className="text-[10px] text-slate-500">
                      {t("predictions.projected")} (+{horizon}m)
                    </p>
                    <p className="text-base font-bold text-gold-400">
                      {formatMetricVal(item.metric, item.projected_value)}
                    </p>
                  </div>
                </div>

                <p className="border-t border-white/[0.06] pt-2 text-[11px] text-slate-400">
                  {item.hours_to_threshold !== null ? (
                    <span dir="ltr" className="font-mono text-amber-300">
                      {t("predictions.etaCeiling")}: ~{item.hours_to_threshold}h
                    </span>
                  ) : (
                    t("predictions.noSaturation")
                  )}
                </p>
              </LuxuryCard>
            ))}
          </div>

          <TelemetryAreaChart
            title={t("predictions.forecastChart")}
            data={prediction.points}
            timeKey="ts"
            emptyMessage={t("predictions.insufficientDesc")}
            series={[
              {
                dataKey: "ram_pct",
                label: t("details.ram"),
                color: "#38BDF8",
                formatter: formatPercent,
              },
              {
                dataKey: "cpu_pct",
                label: t("details.cpu"),
                color: "#E2B96B",
                formatter: formatPercent,
              },
              {
                dataKey: "disk_pct",
                label: "Disk %",
                color: "#10B981",
                formatter: formatPercent,
              },
            ]}
          />
        </>
      )}
    </div>
  );
}
