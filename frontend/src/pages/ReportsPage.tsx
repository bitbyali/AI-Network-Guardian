import {
  BarChart3,
  Check,
  Clock,
  Copy,
  Database,
  Wifi,
} from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import { LuxuryCard } from "../components/ui/LuxuryCard";
import { StatusBadge } from "../components/ui/StatusBadge";
import {
  useFleetHealthReport,
  useOutages,
  useResourceMaxima,
} from "../hooks/useServers";
import { formatBandwidthBps, formatTimestamp } from "../i18n/formatters";
import type {
  FleetHealthReport,
  ServerOutageWindow,
  ServerResourceMax,
} from "../lib/types";

function formatDuration(sec: number | null): string {
  if (sec === null || sec === undefined) return "—";
  const h = Math.floor(sec / 3600);
  const m = Math.floor((sec % 3600) / 60);
  const s = sec % 60;
  if (h > 0) return `${h}h ${m}m ${s}s`;
  if (m > 0) return `${m}m ${s}s`;
  return `${s}s`;
}

export function ReportsPage() {
  const { t, i18n } = useTranslation();
  const locale = i18n.language === "fa" ? "fa" : "en";

  const { data: report } = useFleetHealthReport();
  const { data: outages = [] } = useOutages();
  const { data: resourceMaxima = [] } = useResourceMaxima();

  const typedReport: FleetHealthReport | undefined = report;
  const typedOutages: ServerOutageWindow[] = outages;
  const typedResourceMaxima: ServerResourceMax[] = resourceMaxima;

  const [jsonExpanded, setJsonExpanded] = useState(false);
  const [copiedJson, setCopiedJson] = useState(false);

  const totalServers = typedReport?.total_servers ?? 0;
  const onlineServers = typedReport?.online_servers ?? 0;
  const degradedServers = typedReport?.degraded_servers ?? 0;
  const offlineServers = typedReport?.offline_servers ?? 0;
  const totalOutages = typedReport?.total_outages ?? 0;
  const ongoingOutages = typedReport?.ongoing_outages ?? 0;
  const totalDowntime = typedReport?.total_downtime_sec ?? 0;

  const jsonPayload = {
    generated_at: typedReport?.generated_at ?? new Date().toISOString(),
    summary: locale === "fa"
      ? `گزارش سلامت ناوگان سرورها: ${onlineServers} آنلاین، ${degradedServers} دارای اختلال، ${offlineServers} آفلاین. ${ongoingOutages} قطعی فعال، مجموع قطعی ${formatDuration(totalDowntime)}.`
      : `Fleet health report: ${onlineServers} online, ${degradedServers} degraded, ${offlineServers} offline. ${ongoingOutages} ongoing outages, total downtime ${formatDuration(totalDowntime)}.`,
    totals: {
      servers: totalServers,
      online: onlineServers,
      degraded: degradedServers,
      offline: offlineServers,
    },
    outages: {
      total: totalOutages,
      ongoing: ongoingOutages,
      resolved: totalOutages - ongoingOutages,
      total_downtime_sec: totalDowntime,
    },
    resource_maxima: typedResourceMaxima.map((r) => ({
      server_alias: r.server_alias,
      resource: r.resource,
      max_value: r.max_value,
      threshold_crossed_at: r.threshold_crossed_at,
      recorded_at: r.recorded_at,
    })),
    recent_outages: typedOutages.slice(0, 10).map((o) => ({
      server_alias: o.server_alias,
      severity: o.severity,
      started_at: o.started_at,
      resolved_at: o.resolved_at,
      duration_sec: o.duration_sec,
    })),
  };

  const dir = locale === "fa" ? "rtl" : "ltr";

  return (
    <div dir={dir} className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-100">
            {t("reports.title")}
          </h1>
          <p className="mt-1 text-xs text-slate-400">
            {t("reports.subtitle")}
          </p>
        </div>

        <button
          type="button"
          onClick={() => {
            setJsonExpanded(true);
            if (navigator.clipboard) {
              void navigator.clipboard.writeText(JSON.stringify(jsonPayload, null, 2));
              setCopiedJson(true);
              setTimeout(() => setCopiedJson(false), 2000);
            }
          }}
          className="inline-flex items-center gap-2 rounded-xl border border-white/10 bg-obsidian-850 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-gold-400/40 hover:text-gold-400"
        >
          {copiedJson ? <Check className="h-3.5 w-3.5 text-cyber-emerald" /> : <Copy className="h-3.5 w-3.5" />}
          {copiedJson ? t("servers.copied") : t("reports.exportJson")}
        </button>
      </div>

      {/* Summary cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <LuxuryCard>
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium">{t("reports.totalServers")}</span>
            <Database className="h-4 w-4 text-gold-400" />
          </div>
          <p dir="ltr" className="mt-3 text-start font-mono text-2xl font-bold tabular-nums text-slate-100">
            {totalServers}
          </p>
        </LuxuryCard>

        <LuxuryCard>
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium">{t("reports.onlineServers")}</span>
            <Wifi className="h-4 w-4 text-cyber-emerald" />
          </div>
          <p dir="ltr" className="mt-3 text-start font-mono text-2xl font-bold tabular-nums text-emerald-300">
            {onlineServers}
          </p>
        </LuxuryCard>

        <LuxuryCard>
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium">{t("reports.degradedServers")}</span>
            <Clock className="h-4 w-4 text-cyber-amber" />
          </div>
          <p dir="ltr" className="mt-3 text-start font-mono text-2xl font-bold tabular-nums text-amber-300">
            {degradedServers}
          </p>
        </LuxuryCard>

        <LuxuryCard>
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium">{t("reports.offlineServers")}</span>
            <Database className="h-4 w-4 text-cyber-crimson" />
          </div>
          <p dir="ltr" className="mt-3 text-start font-mono text-2xl font-bold tabular-nums text-rose-300">
            {offlineServers}
          </p>
        </LuxuryCard>
      </div>

      {/* Outages & Resource Maxima side by side */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Outages table */}
        <LuxuryCard className="flex flex-col">
          <div className="mb-4 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-100">
              {t("reports.outagesTitle")}
            </h3>
            <span
              className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${
                ongoingOutages > 0
                  ? "border-cyber-crimson/30 bg-cyber-crimson/10 text-rose-300"
                  : "border-cyber-emerald/30 bg-cyber-emerald/10 text-emerald-300"
              }`}
            >
              {ongoingOutages} {t("reports.ongoing")}
            </span>
          </div>

          {outages.length === 0 ? (
            <div className="flex-1 flex items-center justify-center py-12 text-center text-xs text-slate-500">
              {t("reports.noOutages")}
            </div>
          ) : (
            <div className="flex-1 overflow-y-auto">
              <table className="w-full text-[10px]">
                <thead>
                  <tr className="border-b border-white/[0.07] text-slate-400">
                    <th className="px-4 py-2.5 text-start font-medium">{t("reports.colServer")}</th>
                    <th className="px-4 py-2.5 text-start font-medium">{t("reports.colSeverity")}</th>
                    <th className="px-4 py-2.5 text-start font-medium">{t("reports.colStarted")}</th>
                    <th className="px-4 py-2.5 text-start font-medium">{t("reports.colResolved")}</th>
                    <th className="px-4 py-2.5 text-start font-medium">{t("reports.colDuration")}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/[0.05]">
                  {outages.slice(0, 20).map((o) => (
                    <tr key={o.id} className="hover:bg-white/[0.02]">
                      <td className="px-4 py-3">
                        <div className="min-w-0">
                          <p className="font-mono text-slate-200 truncate">
                            {o.server_alias ?? o.server_id}
                          </p>
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        <StatusBadge status={o.severity} />
                      </td>
                      <td className="px-4 py-3 font-mono text-slate-400">
                        {formatTimestamp(o.started_at, locale, "shortTime")}
                      </td>
                      <td className="px-4 py-3 font-mono text-slate-400">
                        {o.resolved_at
                          ? formatTimestamp(o.resolved_at, locale, "shortTime")
                          : t("reports.ongoing")}
                      </td>
                      <td className="px-4 py-3 font-mono text-slate-400">
                        {o.duration_sec ? formatDuration(o.duration_sec) : t("reports.ongoing")}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </LuxuryCard>

        {/* Resource maxima — server-centric, compact cards */}
        <LuxuryCard className="flex flex-col">
          <div className="mb-4 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-100">
              {t("reports.resourceMaximaTitle")}
            </h3>
          </div>

          {resourceMaxima.length === 0 ? (
            <div className="flex-1 flex items-center justify-center py-12 text-center text-xs text-slate-500">
              {t("reports.noResourceData")}
            </div>
          ) : (
            <div className="flex-1 overflow-y-auto">
              {/* Group maxima by server */}
              {(() => {
                const byServer = new Map<string, ServerResourceMax[]>();
                for (const r of resourceMaxima) {
                  const arr = byServer.get(r.server_id) ?? [];
                  arr.push(r);
                  byServer.set(r.server_id, arr);
                }
                return Array.from(byServer.entries());
              })().slice(0, 12).map(([serverId, items]) => {
                const alias = items[0].server_alias ?? serverId;
                const cpu = items.find((i) => i.resource === "cpu_pct");
                const ram = items.find((i) => i.resource === "ram_pct");
                const disk = items.find((i) => i.resource === "disk_pct");
                const net = items.find((i) => i.resource === "net_throughput_bps");
                const anyCrossed = [cpu, ram, disk, net].some(
                  (i) => i && i.threshold_crossed_at
                );
                const latestRecorded = items.reduce(
                  (prev, cur) =>
                    new Date(cur.recorded_at) > new Date(prev.recorded_at)
                      ? cur
                      : prev,
                  items[0]
                );
                return (
                  <div
                    key={serverId}
                    className="rounded-xl border border-white/[0.06] bg-obsidian-950 p-3 hover:bg-white/[0.02] transition"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                      <div className="min-w-0">
                        <p className="font-mono text-xs text-slate-200 truncate">
                          {alias}
                        </p>
                        <p className="text-[10px] text-slate-500 mt-0.5">
                          {formatTimestamp(latestRecorded.recorded_at, locale, "shortTime")}
                        </p>
                      </div>
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${
                          anyCrossed
                            ? "border-cyber-crimson/30 bg-cyber-crimson/10 text-rose-300"
                            : "border-cyber-emerald/30 bg-cyber-emerald/10 text-emerald-300"
                        }`}
                      >
                        {anyCrossed ? t("reports.thresholdCrossed") : t("reports.normal")}
                      </span>
                    </div>
                    <div className="grid grid-cols-1 sm:grid-cols-4 gap-1.5">
                      {[
                        {
                          label: t("reports.resourceCpu"),
                          value: cpu?.max_value.toFixed(2) ?? "—",
                          unit: "%",
                          crossed: !!cpu?.threshold_crossed_at,
                          crossedAt: cpu?.threshold_crossed_at ?? null,
                        },
                        {
                          label: t("reports.resourceRam"),
                          value: ram?.max_value.toFixed(2) ?? "—",
                          unit: "%",
                          crossed: !!ram?.threshold_crossed_at,
                          crossedAt: ram?.threshold_crossed_at ?? null,
                        },
                        {
                          label: t("reports.resourceDisk"),
                          value: disk?.max_value.toFixed(2) ?? "—",
                          unit: "%",
                          crossed: !!disk?.threshold_crossed_at,
                          crossedAt: disk?.threshold_crossed_at ?? null,
                        },
                        {
                          label: t("reports.resourceNet"),
                          value: net ? formatBandwidthBps(net.max_value) : "—",
                          unit: "",
                          crossed: !!net?.threshold_crossed_at,
                          crossedAt: net?.threshold_crossed_at ?? null,
                        },
                      ].map((m) => (
                        <div
                          key={m.label}
                          className="rounded border border-white/[0.05] bg-obsidian-900 p-2"
                        >
                          <div className="flex items-center justify-between text-[10px] mb-0.5">
                            <span className="text-slate-400">{m.label}</span>
                            {m.crossed ? (
                              <span className="text-rose-300 font-mono">⚠</span>
                            ) : (
                              <span className="text-emerald-300 font-mono">✓</span>
                            )}
                          </div>
                          <div className="font-mono text-slate-100 text-xs dir-ltr">
                            {m.value}{m.unit}
                          </div>
                          {m.crossed && m.crossedAt && (
                            <div className="text-[9px] text-rose-300 mt-0.5">
                              {formatTimestamp(m.crossedAt, locale, "shortTime")}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                );
              })}

            </div>
          )}
        </LuxuryCard>
      </div>

      {/* JSON export panel */}
      <LuxuryCard className="border-gold-400/20">
        <div className="mb-3 flex items-center gap-2">
          <BarChart3 className="h-4 w-4 text-gold-400" />
          <h3 className="text-sm font-semibold text-slate-100">{t("reports.telegramPayload")}</h3>
        </div>
        <button
          type="button"
          onClick={() => setJsonExpanded((p) => !p)}
          className="w-full rounded-xl border border-white/10 bg-obsidian-950 px-3 py-2 text-left text-xs text-slate-300 hover:bg-white/5"
        >
          {jsonExpanded ? t("reports.hideJson") : t("reports.showJson")}
        </button>
        {jsonExpanded && (
          <pre dir="ltr" className="mt-3 overflow-x-auto rounded-xl border border-white/10 bg-obsidian-950 p-3.5 font-mono text-[10px] leading-relaxed text-slate-300 max-h-96 overflow-y-auto">
            {JSON.stringify(jsonPayload, null, 2)}
          </pre>
        )}
      </LuxuryCard>
    </div>
  );
}
