import { Activity, ArrowUpRight, Cpu, Radio, Server, Wifi } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { TelemetryAreaChart } from "../components/charts/TelemetryAreaChart";
import { LuxuryCard } from "../components/ui/LuxuryCard";
import { StatusBadge, SyntheticNodeBadge } from "../components/ui/StatusBadge";
import { useLiveTelemetry } from "../hooks/useLiveTelemetry";
import { useFleetMetrics, useServersList } from "../hooks/useServers";
import { formatBandwidthBps, formatPercent, formatTimestamp } from "../i18n/formatters";
import type { BucketInterval, SupportedLocale } from "../lib/types";

type OverviewRangeKey = "1h" | "24h" | "7d" | "30d";

const OVERVIEW_RANGES: Array<{
  key: OverviewRangeKey;
  bucket: BucketInterval;
  lookbackMinutes: number;
  xAxisMode: "shortTime" | "shortDate";
}> = [
  { key: "1h", bucket: "1m", lookbackMinutes: 60, xAxisMode: "shortTime" },
  { key: "24h", bucket: "1h", lookbackMinutes: 1440, xAxisMode: "shortTime" },
  { key: "7d", bucket: "1h", lookbackMinutes: 10080, xAxisMode: "shortDate" },
  { key: "30d", bucket: "6h", lookbackMinutes: 43200, xAxisMode: "shortDate" },
];

export function OverviewPage() {
  const { t, i18n } = useTranslation();
  const locale: SupportedLocale = i18n.language === "fa" ? "fa" : "en";
  const [rangeKey, setRangeKey] = useState<OverviewRangeKey>("24h");

  const activeRange = OVERVIEW_RANGES.find((r) => r.key === rangeKey) ?? OVERVIEW_RANGES[1];
  const { data: servers = [] } = useServersList();
  const { data: fleetSeries } = useFleetMetrics(activeRange.bucket, activeRange.lookbackMinutes);
  const { recentEvents, latestByServer } = useLiveTelemetry();

  const fleetPoints = fleetSeries?.points ?? [];
  const lastStoredBucket = fleetPoints.length > 0 ? fleetPoints[fleetPoints.length - 1] : undefined;

  const onlineCount = servers.filter((s) => s.status === "online").length;
  const latestList = Object.values(latestByServer);

  const totalThroughput =
    latestList.length > 0
      ? latestList.reduce((acc, item) => acc + item.net_rx_bps + item.net_tx_bps, 0)
      : lastStoredBucket
        ? lastStoredBucket.net_rx_bps_avg + lastStoredBucket.net_tx_bps_avg
        : 0;

  const avgCpu =
    latestList.length > 0
      ? latestList.reduce((acc, item) => acc + item.cpu_pct, 0) / latestList.length
      : lastStoredBucket?.cpu_pct_avg ?? 0;

  const avgRam =
    latestList.length > 0
      ? latestList.reduce((acc, item) => acc + item.ram_pct, 0) / latestList.length
      : lastStoredBucket?.ram_pct_avg ?? 0;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-100">{t("overview.title")}</h1>
          <p className="mt-1 text-xs text-slate-400">{t("overview.subtitle")}</p>
        </div>

        <div className="flex flex-wrap items-center gap-1.5 rounded-xl border border-white/10 bg-obsidian-900 p-1">
          <span className="px-2 text-xs text-slate-400">{t("details.rangeLabel")}:</span>
          {OVERVIEW_RANGES.map((r) => (
            <button
              key={r.key}
              type="button"
              onClick={() => setRangeKey(r.key)}
              className={`rounded-lg px-2.5 py-1 text-xs transition ${
                rangeKey === r.key
                  ? "bg-gold-500 font-semibold text-obsidian-950"
                  : "text-slate-300 hover:bg-white/5"
              }`}
            >
              {t(`ranges.${r.key}`)}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <LuxuryCard>
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium">{t("overview.totalNodes")}</span>
            <Server className="h-4 w-4 text-gold-400" />
          </div>
          <p dir="ltr" className="mt-3 text-start font-mono text-2xl font-bold tabular-nums text-slate-100">
            {servers.length}
          </p>
        </LuxuryCard>

        <LuxuryCard>
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium">{t("overview.onlineNodes")}</span>
            <Wifi className="h-4 w-4 text-cyber-emerald" />
          </div>
          <p dir="ltr" className="mt-3 text-start font-mono text-2xl font-bold tabular-nums text-emerald-300">
            {onlineCount} / {servers.length}
          </p>
        </LuxuryCard>

        <LuxuryCard>
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium">{t("overview.liveThroughput")}</span>
            <Cpu className="h-4 w-4 text-cyber-cyan" />
          </div>
          <p dir="ltr" className="mt-3 text-start font-mono text-2xl font-bold tabular-nums text-cyber-cyan">
            {formatBandwidthBps(totalThroughput)}
          </p>
        </LuxuryCard>

        <LuxuryCard>
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium">{t("overview.avgCpuRam")}</span>
            <Activity className="h-4 w-4 text-cyber-emerald" />
          </div>
          <p dir="ltr" className="mt-3 text-start font-mono text-2xl font-bold tabular-nums text-emerald-300">
            {avgCpu.toFixed(1)}% / {avgRam.toFixed(1)}%
          </p>
        </LuxuryCard>
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <div className="xl:col-span-2">
          <TelemetryAreaChart
            title={t("details.cpuRamDiskChart")}
            subtitle={`${t(`ranges.${activeRange.key}`)} · ${t("overview.retentionBadge")}`}
            data={fleetPoints}
            timeKey="bucket"
            xAxisMode={activeRange.xAxisMode}
            emptyMessage={t("details.noMetrics")}
            series={[
              {
                dataKey: "cpu_pct_avg",
                label: t("details.cpu"),
                color: "#E2B96B",
                formatter: formatPercent,
              },
              {
                dataKey: "ram_pct_avg",
                label: t("details.ram"),
                color: "#38BDF8",
                formatter: formatPercent,
              },
              {
                dataKey: "disk_pct_avg",
                label: t("details.disk"),
                color: "#10B981",
                formatter: formatPercent,
              },
            ]}
          />
        </div>

        <LuxuryCard className="flex flex-col">
          <div className="mb-3 flex items-center gap-2">
            <Radio className="h-4 w-4 text-cyber-emerald" />
            <h3 className="text-sm font-semibold text-slate-100">
              {t("overview.liveStreamTitle")}
            </h3>
          </div>

          {recentEvents.length === 0 ? (
            <div className="flex flex-1 items-center justify-center py-12 text-center text-xs text-slate-500">
              {t("overview.waitingEvents")}
            </div>
          ) : (
            <div className="max-h-60 space-y-2 overflow-y-auto pe-1">
              {recentEvents.slice(0, 8).map((ev, idx) => (
                <div
                  key={`${ev.server_id}-${ev.ts}-${idx}`}
                  className="flex items-center justify-between rounded-xl border border-white/[0.05] bg-obsidian-950/70 px-3 py-2 text-xs"
                >
                  <div className="min-w-0">
                    <p dir="ltr" className="truncate font-mono font-medium text-slate-200">
                      {ev.slug}
                    </p>
                    <p className="font-mono text-[10px] text-slate-500">
                      {formatTimestamp(ev.ts, locale, "shortTime")}
                    </p>
                  </div>
                  <div dir="ltr" className="text-end font-mono text-[11px] tabular-nums">
                    <span className="text-gold-400">CPU {ev.cpu_pct.toFixed(1)}%</span>
                    <span className="mx-1.5 text-slate-600">|</span>
                    <span className="text-sky-300">RAM {ev.ram_pct.toFixed(1)}%</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </LuxuryCard>
      </div>

      <LuxuryCard>
        <h3 className="mb-4 text-sm font-semibold text-slate-100">{t("overview.fleetHealth")}</h3>
        {servers.length === 0 ? (
          <p className="text-xs text-slate-400">{t("servers.empty")}</p>
        ) : (
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
            {servers.map((srv) => (
              <div
                key={srv.id}
                className="flex items-center justify-between rounded-xl border border-white/[0.06] bg-obsidian-950/75 p-4"
              >
                <div className="min-w-0 space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="truncate text-sm font-semibold text-slate-100">
                      {srv.display_name}
                    </span>
                    <SyntheticNodeBadge slug={srv.slug} />
                  </div>
                  <p dir="ltr" className="font-mono text-xs text-slate-400">
                    {srv.slug} · {srv.opaque_alias}
                  </p>
                </div>
                <div className="flex flex-col items-end gap-2">
                  <StatusBadge status={srv.status} />
                  <Link
                    to={`/servers/${srv.id}`}
                    className="inline-flex items-center gap-1 text-xs font-medium text-gold-400 hover:underline"
                  >
                    {t("overview.viewDetails")}
                    <ArrowUpRight className="h-3.5 w-3.5" />
                  </Link>
                </div>
              </div>
            ))}
          </div>
        )}
      </LuxuryCard>
    </div>
  );
}
