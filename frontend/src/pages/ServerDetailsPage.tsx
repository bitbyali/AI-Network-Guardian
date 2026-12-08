import { Activity, ArrowLeft, Cpu, HardDrive, Network, Trash2 } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useParams } from "react-router-dom";

import { TelemetryAreaChart } from "../components/charts/TelemetryAreaChart";
import { LuxuryCard } from "../components/ui/LuxuryCard";
import { StatusBadge, SyntheticNodeBadge } from "../components/ui/StatusBadge";
import { useAuth } from "../hooks/useAuth";
import { useDeleteServer, useServerDetail, useServerMetrics } from "../hooks/useServers";
import {
  formatBandwidthBps,
  formatBytesVolume,
  formatPercent,
} from "../i18n/formatters";
import type { BucketInterval, TimeRangeKey } from "../lib/types";

interface RangeOption {
  key: TimeRangeKey;
  bucket: BucketInterval;
  lookbackMinutes: number;
  bucketSeconds: number;
  xAxisMode: "shortTime" | "shortDate";
}

const TIME_RANGES: RangeOption[] = [
  { key: "15m", bucket: "10s", lookbackMinutes: 15, bucketSeconds: 10, xAxisMode: "shortTime" },
  { key: "1h", bucket: "1m", lookbackMinutes: 60, bucketSeconds: 60, xAxisMode: "shortTime" },
  { key: "6h", bucket: "5m", lookbackMinutes: 360, bucketSeconds: 300, xAxisMode: "shortTime" },
  { key: "24h", bucket: "1h", lookbackMinutes: 1440, bucketSeconds: 3600, xAxisMode: "shortTime" },
  { key: "7d", bucket: "1h", lookbackMinutes: 10080, bucketSeconds: 3600, xAxisMode: "shortDate" },
  { key: "30d", bucket: "6h", lookbackMinutes: 43200, bucketSeconds: 21600, xAxisMode: "shortDate" },
];

export function ServerDetailsPage() {
  const { serverId } = useParams<{ serverId: string }>();
  const navigate = useNavigate();
  const { t } = useTranslation();
  const { isAdmin } = useAuth();
  const deleteMutation = useDeleteServer();
  const [rangeKey, setRangeKey] = useState<TimeRangeKey>("24h");
  const [confirmDelete, setConfirmDelete] = useState(false);

  const activeRange = TIME_RANGES.find((r) => r.key === rangeKey) ?? TIME_RANGES[3];
  const { data: server } = useServerDetail(serverId);
  const { data: series } = useServerMetrics(
    serverId,
    activeRange.bucket,
    activeRange.lookbackMinutes,
  );
  const points = series?.points ?? [];

  const avgCpu =
    points.length > 0 ? points.reduce((acc, p) => acc + p.cpu_pct_avg, 0) / points.length : 0;
  const maxCpu = points.length > 0 ? Math.max(...points.map((p) => p.cpu_pct_avg)) : 0;

  const avgRam =
    points.length > 0 ? points.reduce((acc, p) => acc + p.ram_pct_avg, 0) / points.length : 0;
  const maxRam = points.length > 0 ? Math.max(...points.map((p) => p.ram_pct_avg)) : 0;

  const avgDisk =
    points.length > 0 ? points.reduce((acc, p) => acc + p.disk_pct_avg, 0) / points.length : 0;
  const maxDisk = points.length > 0 ? Math.max(...points.map((p) => p.disk_pct_avg)) : 0;

  const avgNetBps =
    points.length > 0
      ? points.reduce((acc, p) => acc + p.net_rx_bps_avg + p.net_tx_bps_avg, 0) / points.length
      : 0;
  const estTotalVolumeBytes = points.reduce(
    (acc, p) => acc + (p.net_rx_bps_avg + p.net_tx_bps_avg) * activeRange.bucketSeconds,
    0,
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="space-y-1">
          <Link
            to="/servers"
            className="inline-flex items-center gap-1.5 text-xs text-slate-400 hover:text-gold-400"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            {t("details.backToServers")}
          </Link>
          {server ? (
            <div className="flex flex-wrap items-center gap-3">
              <h1 className="text-xl font-bold text-slate-100">{server.display_name}</h1>
              <StatusBadge status={server.status} />
              <SyntheticNodeBadge slug={server.slug} />
              <code
                dir="ltr"
                className="rounded bg-white/[0.06] px-2 py-0.5 font-mono text-xs text-sky-300"
              >
                {server.opaque_alias}
              </code>
            </div>
          ) : null}
          <p className="text-xs text-slate-400">{t("details.retentionSubtitle")}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex flex-wrap items-center gap-1.5 rounded-xl border border-white/10 bg-obsidian-900 p-1">
            <span className="px-2 text-xs text-slate-400">{t("details.rangeLabel")}:</span>
            {TIME_RANGES.map((r) => (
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

          {isAdmin && server ? (
            confirmDelete ? (
              <div className="flex items-center gap-1.5 rounded-xl border border-rose-500/40 bg-rose-500/10 p-1 text-xs">
                <button
                  type="button"
                  disabled={deleteMutation.isPending}
                  onClick={async () => {
                    await deleteMutation.mutateAsync(server.id);
                    navigate("/servers");
                  }}
                  className="rounded-lg bg-rose-500 px-2.5 py-1 font-semibold text-white hover:bg-rose-400"
                >
                  {t("servers.confirmDeleteBtn")}
                </button>
                <button
                  type="button"
                  onClick={() => setConfirmDelete(false)}
                  className="rounded-lg px-2 py-1 text-slate-300 hover:bg-white/5"
                >
                  {t("servers.cancel")}
                </button>
              </div>
            ) : (
              <button
                type="button"
                onClick={() => setConfirmDelete(true)}
                className="inline-flex items-center gap-1.5 rounded-xl border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs font-medium text-rose-300 hover:bg-rose-500/20"
              >
                <Trash2 className="h-3.5 w-3.5" />
                {t("servers.deleteNode")}
              </button>
            )
          ) : null}
        </div>
      </div>

      {/* Historical Window Summary Cards (up to 30 days) */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <LuxuryCard>
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium">{t("details.cpu")}</span>
            <Cpu className="h-4 w-4 text-gold-400" />
          </div>
          <p dir="ltr" className="mt-2.5 font-mono text-xl font-bold tabular-nums text-gold-400">
            {avgCpu.toFixed(1)}%
          </p>
          <p className="mt-1 text-[11px] text-slate-400">
            {t("details.avgPeakSummary", {
              avg: `${avgCpu.toFixed(1)}%`,
              peak: `${maxCpu.toFixed(1)}%`,
            })}
          </p>
        </LuxuryCard>

        <LuxuryCard>
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium">{t("details.ram")}</span>
            <Activity className="h-4 w-4 text-cyber-cyan" />
          </div>
          <p dir="ltr" className="mt-2.5 font-mono text-xl font-bold tabular-nums text-sky-300">
            {avgRam.toFixed(1)}%
          </p>
          <p className="mt-1 text-[11px] text-slate-400">
            {t("details.avgPeakSummary", {
              avg: `${avgRam.toFixed(1)}%`,
              peak: `${maxRam.toFixed(1)}%`,
            })}
          </p>
        </LuxuryCard>

        <LuxuryCard>
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium">{t("details.disk")}</span>
            <HardDrive className="h-4 w-4 text-cyber-emerald" />
          </div>
          <p dir="ltr" className="mt-2.5 font-mono text-xl font-bold tabular-nums text-emerald-300">
            {avgDisk.toFixed(1)}%
          </p>
          <p className="mt-1 text-[11px] text-slate-400">
            {t("details.avgPeakSummary", {
              avg: `${avgDisk.toFixed(1)}%`,
              peak: `${maxDisk.toFixed(1)}%`,
            })}
          </p>
        </LuxuryCard>

        <LuxuryCard>
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium">{t("details.bandwidthChart")}</span>
            <Network className="h-4 w-4 text-violet-400" />
          </div>
          <p dir="ltr" className="mt-2.5 font-mono text-xl font-bold tabular-nums text-violet-300">
            {formatBandwidthBps(avgNetBps)}
          </p>
          <p className="mt-1 text-[11px] text-slate-400">
            {t("details.volumeSummary", { volume: formatBytesVolume(estTotalVolumeBytes) })}
          </p>
        </LuxuryCard>
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <TelemetryAreaChart
          title={t("details.cpuRamDiskChart")}
          subtitle={`${t(`ranges.${activeRange.key}`)} · ${t("details.bucketLabel")}: ${activeRange.bucket}`}
          data={points}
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

        <TelemetryAreaChart
          title={t("details.bandwidthChart")}
          subtitle={`${t(`ranges.${activeRange.key}`)} · ${t("details.bucketLabel")}: ${activeRange.bucket}`}
          data={points}
          timeKey="bucket"
          xAxisMode={activeRange.xAxisMode}
          yAxisFormatter={formatBandwidthBps}
          emptyMessage={t("details.noMetrics")}
          series={[
            {
              dataKey: "net_rx_bps_avg",
              label: t("details.rx"),
              color: "#10B981",
              formatter: formatBandwidthBps,
            },
            {
              dataKey: "net_tx_bps_avg",
              label: t("details.tx"),
              color: "#A78BFA",
              formatter: formatBandwidthBps,
            },
          ]}
        />
      </div>

      {server ? (
        <LuxuryCard>
          <h3 className="mb-3 text-sm font-semibold text-slate-100">
            {t("details.allowedUnits")}
          </h3>
          {server.allowed_services.length === 0 ? (
            <p className="text-xs text-slate-400">{t("details.noUnits")}</p>
          ) : (
            <div className="flex flex-wrap gap-2">
              {server.allowed_services.map((unit) => (
                <span
                  key={unit}
                  dir="ltr"
                  className="rounded-lg border border-white/10 bg-obsidian-950 px-3 py-1 font-mono text-xs text-emerald-300"
                >
                  {unit}
                </span>
              ))}
            </div>
          )}
        </LuxuryCard>
      ) : null}
    </div>
  );
}
