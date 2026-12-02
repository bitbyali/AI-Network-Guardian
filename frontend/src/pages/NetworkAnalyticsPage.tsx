import { useState } from "react";
import { useTranslation } from "react-i18next";

import { TelemetryAreaChart } from "../components/charts/TelemetryAreaChart";
import { useServerMetrics, useServersList } from "../hooks/useServers";
import { formatBandwidthBps, formatPercent } from "../i18n/formatters";

export function NetworkAnalyticsPage() {
  const { t } = useTranslation();
  const { data: servers = [] } = useServersList();
  const [selectedId, setSelectedId] = useState<string>("");

  const activeServerId = selectedId || servers[0]?.id;
  const { data: series } = useServerMetrics(activeServerId, "1m", 60);
  const points = series?.points ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-100">{t("network.title")}</h1>
          <p className="mt-1 text-xs text-slate-400">{t("network.subtitle")}</p>
        </div>

        {servers.length > 0 ? (
          <div className="flex items-center gap-2 text-xs">
            <span className="text-slate-400">{t("network.selectNode")}:</span>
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
          </div>
        ) : null}
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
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
              color: "#38BDF8",
              formatter: formatBandwidthBps,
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
              color: "#E2B96B",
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
    </div>
  );
}
