import { ArrowLeft } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";

import { TelemetryAreaChart } from "../components/charts/TelemetryAreaChart";
import { LuxuryCard } from "../components/ui/LuxuryCard";
import { StatusBadge, SyntheticNodeBadge } from "../components/ui/StatusBadge";
import { useServerDetail, useServerMetrics } from "../hooks/useServers";
import { formatBandwidthBps, formatPercent } from "../i18n/formatters";
import type { BucketInterval } from "../lib/types";

const BUCKETS: BucketInterval[] = ["10s", "1m", "5m", "1h"];

export function ServerDetailsPage() {
  const { serverId } = useParams<{ serverId: string }>();
  const { t } = useTranslation();
  const [bucket, setBucket] = useState<BucketInterval>("1m");

  const { data: server } = useServerDetail(serverId);
  const lookback = bucket === "10s" ? 15 : bucket === "1m" ? 60 : bucket === "5m" ? 360 : 1440;
  const { data: series } = useServerMetrics(serverId, bucket, lookback);
  const points = series?.points ?? [];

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
              <code dir="ltr" className="rounded bg-white/[0.06] px-2 py-0.5 font-mono text-xs text-sky-300">
                {server.opaque_alias}
              </code>
            </div>
          ) : null}
        </div>

        <div className="flex items-center gap-2 rounded-xl border border-white/10 bg-obsidian-900 p-1">
          <span className="px-2 text-xs text-slate-400">{t("details.bucketLabel")}:</span>
          {BUCKETS.map((b) => (
            <button
              key={b}
              type="button"
              dir="ltr"
              onClick={() => setBucket(b)}
              className={`rounded-lg px-2.5 py-1 font-mono text-xs transition ${
                bucket === b
                  ? "bg-gold-500 font-semibold text-obsidian-950"
                  : "text-slate-300 hover:bg-white/5"
              }`}
            >
              {b}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <TelemetryAreaChart
          title={t("details.cpuRamChart")}
          data={points}
          timeKey="bucket"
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
          ]}
        />

        <TelemetryAreaChart
          title={t("details.bandwidthChart")}
          data={points}
          timeKey="bucket"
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

        <TelemetryAreaChart
          title={t("details.socketsChart")}
          data={points}
          timeKey="bucket"
          emptyMessage={t("details.noMetrics")}
          series={[
            {
              dataKey: "sock_established_max",
              label: t("details.established"),
              color: "#38BDF8",
              formatter: (v) => String(Math.round(v)),
            },
            {
              dataKey: "sock_syn_recv_max",
              label: t("details.synRecv"),
              color: "#F43F5E",
              formatter: (v) => String(Math.round(v)),
            },
          ]}
        />

        <TelemetryAreaChart
          title={t("details.qualityChart")}
          data={points}
          timeKey="bucket"
          emptyMessage={t("details.noMetrics")}
          series={[
            {
              dataKey: "tcp_latency_ms_avg",
              label: t("details.latencyMs"),
              color: "#F59E0B",
              formatter: (v) => `${v.toFixed(1)} ms`,
            },
            {
              dataKey: "packet_loss_pct_avg",
              label: t("details.lossPct"),
              color: "#F43F5E",
              formatter: formatPercent,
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
