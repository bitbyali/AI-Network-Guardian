import {
  Activity,
  AlertTriangle,
  ArrowUpRight,
  BarChart3,
  Check,
  CheckCircle2,
  Clock,
  Copy,
  Download,
  FileSpreadsheet,
  HardDrive,
  Printer,
  RefreshCw,
  Send,
  ShieldCheck,
  Wifi,
} from "lucide-react";
import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { TelemetryAreaChart } from "../components/charts/TelemetryAreaChart";
import { LuxuryCard } from "../components/ui/LuxuryCard";
import { StatusBadge } from "../components/ui/StatusBadge";
import {
  useAnalyticalReport,
  useFleetMetrics,
  useServerMetrics,
  useServersList,
} from "../hooks/useServers";
import {
  formatBandwidthBps,
  formatBytesVolume,
  formatPercent,
  formatTimestamp,
} from "../i18n/formatters";
import {
  buildHumanTelegramReport,
  buildPlainLanguageInsight,
  exportReportToCsv,
  exportReportToExcel,
  formatHumanDuration,
} from "../lib/reportExporters";
import type {
  BucketInterval,
  ServerResourceMax,
  SupportedLocale,
} from "../lib/types";

type ReportRangeKey = "1h" | "24h" | "7d" | "30d";

const REPORT_RANGES: Array<{
  key: ReportRangeKey;
  bucket: BucketInterval;
  lookbackMinutes: number;
  xAxisMode: "shortTime" | "shortDate";
}> = [
  { key: "1h", bucket: "1m", lookbackMinutes: 60, xAxisMode: "shortTime" },
  { key: "24h", bucket: "1h", lookbackMinutes: 1440, xAxisMode: "shortTime" },
  { key: "7d", bucket: "1h", lookbackMinutes: 10080, xAxisMode: "shortDate" },
  { key: "30d", bucket: "6h", lookbackMinutes: 43200, xAxisMode: "shortDate" },
];

function utilBarColor(pct: number, threshold = 90): string {
  if (pct >= threshold) return "bg-rose-500";
  if (pct >= threshold * 0.75) return "bg-amber-400";
  return "bg-emerald-400";
}

export function ReportsPage() {
  const { t, i18n } = useTranslation();
  const locale: SupportedLocale = i18n.language === "fa" ? "fa" : "en";
  const dir = locale === "fa" ? "rtl" : "ltr";

  const [rangeKey, setRangeKey] = useState<ReportRangeKey>("24h");
  const [selectedServerId, setSelectedServerId] = useState<string>("all");
  const [comparisonMode, setComparisonMode] = useState<"resources" | "traffic">("resources");
  const [trendMode, setTrendMode] = useState<"resources" | "bandwidth">("resources");
  const [outageFilter, setOutageFilter] = useState<"all" | "ongoing" | "resolved">("all");
  const [telegramTab, setTelegramTab] = useState<"human" | "json">("human");
  const [copiedMode, setCopiedMode] = useState<"telegram" | "json" | null>(null);
  const [exportingExcel, setExportingExcel] = useState(false);

  const activeRange =
    REPORT_RANGES.find((r) => r.key === rangeKey) ?? REPORT_RANGES[1];
  const periodLabel = t(`ranges.${activeRange.key}`);

  const { data: allServers = [] } = useServersList();
  const {
    data: report,
    isFetching,
    refetch,
  } = useAnalyticalReport(
    activeRange.lookbackMinutes,
    selectedServerId === "all" ? undefined : selectedServerId,
  );

  const isSingleServer = selectedServerId !== "all";
  const { data: fleetSeries } = useFleetMetrics(
    activeRange.bucket,
    activeRange.lookbackMinutes,
  );
  const { data: singleSeries } = useServerMetrics(
    isSingleServer ? selectedServerId : undefined,
    activeRange.bucket,
    activeRange.lookbackMinutes,
  );

  const timeSeriesPoints = isSingleServer
    ? (singleSeries?.points ?? [])
    : (fleetSeries?.points ?? []);

  const plainInsight = useMemo(
    () => (report ? buildPlainLanguageInsight(report, periodLabel, locale) : ""),
    [report, periodLabel, locale],
  );

  const humanTelegramText = useMemo(
    () => (report ? buildHumanTelegramReport(report, periodLabel, locale) : ""),
    [report, periodLabel, locale],
  );

  const botJsonPayload = useMemo(() => {
    if (!report) return {};
    return {
      generated_at: report.generated_at,
      window: activeRange.key,
      lookback_minutes: report.lookback_minutes,
      health_grade: report.health_grade,
      summary: plainInsight,
      fleet: {
        total_servers: report.total_servers,
        online: report.online_servers,
        provisioning: report.provisioning_servers,
        degraded: report.degraded_servers,
        offline: report.offline_servers,
        sla_uptime_pct: report.fleet_sla_pct,
        cpu_avg_pct: report.fleet_cpu_avg,
        cpu_max_pct: report.fleet_cpu_max,
        ram_avg_pct: report.fleet_ram_avg,
        ram_max_pct: report.fleet_ram_max,
        total_rx_bytes: report.total_rx_bytes,
        total_tx_bytes: report.total_tx_bytes,
        total_traffic_bytes: report.total_traffic_bytes,
        peak_bandwidth_bps: report.fleet_peak_bandwidth_bps,
      },
      outages: {
        total: report.total_outages,
        ongoing: report.ongoing_outages,
        resolved: report.resolved_outages,
        total_downtime_sec: report.total_downtime_sec,
        items: report.outages.slice(0, 20),
      },
      servers: report.servers.map((s) => ({
        slug: s.slug,
        display_name: s.display_name,
        status: s.status,
        sla_uptime_pct: s.sla_uptime_pct,
        cpu_avg: s.cpu_avg,
        cpu_max: s.cpu_max,
        ram_avg: s.ram_avg,
        ram_max: s.ram_max,
        disk_max: s.disk_max,
        rx_bytes: s.rx_bytes,
        tx_bytes: s.tx_bytes,
        total_bytes: s.total_bytes,
        outage_count: s.outage_count,
        downtime_sec: s.downtime_sec,
      })),
    };
  }, [report, activeRange.key, plainInsight]);

  const comparisonData = useMemo(() => {
    if (!report) return [];
    return report.servers.map((s) => ({
      name: s.display_name || s.slug,
      slug: s.slug,
      cpuAvg: s.cpu_avg,
      cpuMax: s.cpu_max,
      ramAvg: s.ram_avg,
      ramMax: s.ram_max,
      rxBytes: s.rx_bytes,
      txBytes: s.tx_bytes,
    }));
  }, [report]);

  const filteredOutages = useMemo(() => {
    const list = report?.outages ?? [];
    if (outageFilter === "ongoing") {
      return list.filter((o) => !o.resolved_at);
    }
    if (outageFilter === "resolved") {
      return list.filter((o) => Boolean(o.resolved_at));
    }
    return list;
  }, [report?.outages, outageFilter]);

  const groupedMaxima = useMemo(() => {
    const byServer = new Map<string, ServerResourceMax[]>();
    for (const r of report?.resource_maxima ?? []) {
      const arr = byServer.get(r.server_id) ?? [];
      arr.push(r);
      byServer.set(r.server_id, arr);
    }
    return Array.from(byServer.entries());
  }, [report?.resource_maxima]);

  const handleCopyText = (mode: "telegram" | "json") => {
    if (!navigator.clipboard) return;
    const text =
      mode === "telegram"
        ? humanTelegramText
        : JSON.stringify(botJsonPayload, null, 2);
    void navigator.clipboard.writeText(text);
    setCopiedMode(mode);
    setTimeout(() => setCopiedMode(null), 2200);
  };

  const handleExcelExport = async () => {
    if (!report || exportingExcel) return;
    setExportingExcel(true);
    try {
      await exportReportToExcel(
        report,
        timeSeriesPoints,
        activeRange.key,
        periodLabel,
        locale,
      );
    } finally {
      setExportingExcel(false);
    }
  };

  const gradeBadge = (() => {
    const grade = report?.health_grade ?? "idle";
    if (grade === "healthy") {
      return {
        label: t("reports.gradeHealthy"),
        cls: "border-emerald-400/30 bg-emerald-500/10 text-emerald-300",
        bannerCls: "border-emerald-500/25 bg-emerald-500/[0.04]",
        Icon: CheckCircle2,
      };
    }
    if (grade === "warning") {
      return {
        label: t("reports.gradeWarning"),
        cls: "border-amber-400/30 bg-amber-500/10 text-amber-300",
        bannerCls: "border-amber-500/25 bg-amber-500/[0.04]",
        Icon: AlertTriangle,
      };
    }
    if (grade === "critical") {
      return {
        label: t("reports.gradeCritical"),
        cls: "border-rose-400/30 bg-rose-500/10 text-rose-300",
        bannerCls: "border-rose-500/25 bg-rose-500/[0.05]",
        Icon: AlertTriangle,
      };
    }
    return {
      label: t("reports.gradeIdle"),
      cls: "border-slate-400/30 bg-slate-500/10 text-slate-300",
      bannerCls: "border-white/10 bg-obsidian-900/70",
      Icon: Clock,
    };
  })();

  const cpuThreshold = report?.thresholds.cpu_pct ?? 90;
  const ramThreshold = report?.thresholds.ram_pct ?? 90;
  const diskThreshold = report?.thresholds.disk_pct ?? 90;

  return (
    <div dir={dir} className="space-y-6">
      {/* Header + Filter & Export Controls */}
      <div className="flex flex-col gap-4 xl:flex-row xl:items-center xl:justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-100">
            {t("reports.title")}
          </h1>
          <p className="mt-1 text-xs text-slate-400">
            {t("reports.subtitle")}
          </p>
        </div>

        {/* Action & Export Toolbar */}
        <div className="no-print flex flex-wrap items-center gap-2">
          <button
            type="button"
            disabled={!report || exportingExcel}
            onClick={() => void handleExcelExport()}
            className="inline-flex items-center gap-1.5 rounded-xl border border-gold-400/40 bg-gold-500/15 px-3 py-1.5 text-xs font-semibold text-gold-300 transition hover:bg-gold-500/25 disabled:opacity-50"
          >
            <FileSpreadsheet className="h-3.5 w-3.5" />
            {t("reports.exportExcel")}
          </button>

          <button
            type="button"
            disabled={!report}
            onClick={() =>
              report && exportReportToCsv(report, activeRange.key, locale)
            }
            className="inline-flex items-center gap-1.5 rounded-xl border border-white/10 bg-obsidian-850 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-white/25 hover:text-white disabled:opacity-50"
          >
            <Download className="h-3.5 w-3.5 text-cyber-cyan" />
            {t("reports.exportCsv")}
          </button>

          <button
            type="button"
            onClick={() => window.print()}
            className="inline-flex items-center gap-1.5 rounded-xl border border-white/10 bg-obsidian-850 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-white/25 hover:text-white"
          >
            <Printer className="h-3.5 w-3.5 text-slate-300" />
            {t("reports.printPdf")}
          </button>

          <button
            type="button"
            disabled={!report}
            onClick={() => handleCopyText("telegram")}
            className="inline-flex items-center gap-1.5 rounded-xl border border-sky-400/30 bg-sky-500/10 px-3 py-1.5 text-xs font-medium text-sky-300 transition hover:bg-sky-500/20 disabled:opacity-50"
          >
            {copiedMode === "telegram" ? (
              <Check className="h-3.5 w-3.5 text-emerald-400" />
            ) : (
              <Send className="h-3.5 w-3.5" />
            )}
            {copiedMode === "telegram"
              ? t("servers.copied")
              : t("reports.copyTelegram")}
          </button>
        </div>
      </div>

      {/* Filters Bar: Window + Server + Refresh */}
      <div className="no-print flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-white/10 bg-obsidian-900/90 p-3">
        <div className="flex flex-wrap items-center gap-3">
          {/* Period pills */}
          <div className="flex flex-wrap items-center gap-1 rounded-xl border border-white/10 bg-obsidian-950 p-1">
            <span className="px-2 text-xs text-slate-400">
              {t("reports.filterPeriod")}:
            </span>
            {REPORT_RANGES.map((r) => (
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

          {/* Server filter */}
          <div className="flex items-center gap-2">
            <label
              htmlFor="report-server-filter"
              className="text-xs text-slate-400"
            >
              {t("reports.filterServer")}:
            </label>
            <select
              id="report-server-filter"
              value={selectedServerId}
              onChange={(e) => setSelectedServerId(e.target.value)}
              className="rounded-xl border border-white/10 bg-obsidian-950 px-3 py-1.5 text-xs text-slate-200 focus:border-gold-400 focus:outline-none"
            >
              <option value="all">{t("reports.allServers")}</option>
              {allServers.map((srv) => (
                <option key={srv.id} value={srv.id}>
                  {srv.display_name} ({srv.slug})
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="flex items-center gap-3 text-[11px] text-slate-400">
          {report && (
            <span>
              {t("reports.generatedAtLabel")}:{" "}
              <span className="font-mono text-slate-300">
                {formatTimestamp(report.generated_at, locale, "dateTime")}
              </span>
            </span>
          )}
          <button
            type="button"
            onClick={() => void refetch()}
            className="inline-flex items-center gap-1 rounded-lg border border-white/10 bg-obsidian-950 px-2.5 py-1 text-xs text-slate-300 transition hover:border-gold-400/40 hover:text-gold-300"
          >
            <RefreshCw
              className={`h-3.5 w-3.5 ${isFetching ? "animate-spin text-gold-400" : ""}`}
            />
            {t("reports.refreshBtn")}
          </button>
        </div>
      </div>

      {/* Plain-Language Executive Summary Banner */}
      <div
        className={`rounded-2xl border p-4 transition ${gradeBadge.bannerCls}`}
      >
        <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
          <div className="flex items-center gap-2">
            <gradeBadge.Icon className="h-4 w-4 text-gold-400" />
            <h2 className="text-sm font-semibold text-slate-100">
              {t("reports.executiveSummaryTitle")}
            </h2>
          </div>
          <span
            className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${gradeBadge.cls}`}
          >
            {gradeBadge.label}
          </span>
        </div>
        <p className="text-xs leading-6 text-slate-200">{plainInsight}</p>
      </div>

      {/* 4 Understandable Executive KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {/* Card 1: SLA Uptime */}
        <LuxuryCard>
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium">{t("reports.kpiSlaTitle")}</span>
            <ShieldCheck className="h-4 w-4 text-cyber-emerald" />
          </div>
          <p
            dir="ltr"
            className="mt-2.5 text-start font-mono text-2xl font-bold tabular-nums text-emerald-300"
          >
            {report ? `${report.fleet_sla_pct.toFixed(2)}%` : "—"}
          </p>
          <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-white/10">
            <div
              className="h-full rounded-full bg-emerald-400 transition-all"
              style={{
                width: `${Math.min(100, Math.max(0, report?.fleet_sla_pct ?? 0))}%`,
              }}
            />
          </div>
          <p className="mt-2 text-[11px] text-slate-400">
            {t("reports.kpiNodesBreakdown", {
              online: report?.online_servers ?? 0,
              provisioning: report?.provisioning_servers ?? 0,
              down:
                (report?.offline_servers ?? 0) + (report?.degraded_servers ?? 0),
            })}
          </p>
        </LuxuryCard>

        {/* Card 2: Total Bandwidth Volume */}
        <LuxuryCard>
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium">
              {t("reports.kpiTrafficTitle")}
            </span>
            <Wifi className="h-4 w-4 text-cyber-cyan" />
          </div>
          <p
            dir="ltr"
            className="mt-2.5 text-start font-mono text-2xl font-bold tabular-nums text-sky-300"
          >
            {formatBytesVolume(report?.total_traffic_bytes ?? 0)}
          </p>
          <p className="mt-2 text-[11px] text-slate-300">
            {t("reports.kpiDownloadUpload", {
              rx: formatBytesVolume(report?.total_rx_bytes ?? 0),
              tx: formatBytesVolume(report?.total_tx_bytes ?? 0),
            })}
          </p>
          <p className="mt-0.5 text-[11px] text-slate-400">
            {t("reports.kpiPeakSpeed", {
              speed: formatBandwidthBps(report?.fleet_peak_bandwidth_bps ?? 0),
            })}
          </p>
        </LuxuryCard>

        {/* Card 3: CPU & RAM Load */}
        <LuxuryCard>
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium">
              {t("reports.kpiLoadTitle")}
            </span>
            <Activity className="h-4 w-4 text-gold-400" />
          </div>
          <p
            dir="ltr"
            className="mt-2.5 text-start font-mono text-2xl font-bold tabular-nums text-slate-100"
          >
            {report
              ? `${report.fleet_cpu_avg.toFixed(1)}% / ${report.fleet_ram_avg.toFixed(1)}%`
              : "—"}
          </p>
          <p className="mt-2 text-[11px] text-slate-300">
            {t("reports.kpiAvgPeakCpu", {
              avg: formatPercent(report?.fleet_cpu_avg ?? 0),
              max: formatPercent(report?.fleet_cpu_max ?? 0),
            })}
          </p>
          <p className="mt-0.5 text-[11px] text-slate-400">
            {t("reports.kpiAvgPeakRam", {
              avg: formatPercent(report?.fleet_ram_avg ?? 0),
              max: formatPercent(report?.fleet_ram_max ?? 0),
            })}
          </p>
        </LuxuryCard>

        {/* Card 4: Outages & Downtime */}
        <LuxuryCard>
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium">
              {t("reports.kpiOutagesTitle")}
            </span>
            <Clock
              className={`h-4 w-4 ${
                (report?.ongoing_outages ?? 0) > 0
                  ? "text-rose-400"
                  : "text-emerald-400"
              }`}
            />
          </div>
          <p
            className={`mt-2.5 font-mono text-xl font-bold tabular-nums ${
              (report?.ongoing_outages ?? 0) > 0
                ? "text-rose-300"
                : "text-slate-100"
            }`}
          >
            {formatHumanDuration(report?.total_downtime_sec ?? 0, locale)}
          </p>
          <p className="mt-2 text-[11px] text-slate-300">
            {t("reports.kpiOutagesSub", {
              ongoing: report?.ongoing_outages ?? 0,
              resolved: report?.resolved_outages ?? 0,
            })}
          </p>
          <p className="mt-0.5 text-[11px] text-slate-400">
            {t("reports.resourceDisk")}: {formatPercent(report?.fleet_disk_max ?? 0)}
          </p>
        </LuxuryCard>
      </div>

      {/* Visual Analytics Section: Server Comparison BarChart + Historical Trend */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        {/* Chart 1: Server-by-Server Visual Comparison */}
        <LuxuryCard className="flex flex-col">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-semibold text-slate-100">
                {t("reports.comparisonChartTitle")}
              </h3>
              <p className="mt-0.5 text-[11px] text-slate-400">
                {t("reports.comparisonChartSubtitle")}
              </p>
            </div>
            <div className="no-print flex items-center gap-1 rounded-xl border border-white/10 bg-obsidian-950 p-1 text-[11px]">
              <button
                type="button"
                onClick={() => setComparisonMode("resources")}
                className={`rounded-lg px-2.5 py-1 transition ${
                  comparisonMode === "resources"
                    ? "bg-gold-500 font-semibold text-obsidian-950"
                    : "text-slate-300 hover:bg-white/5"
                }`}
              >
                {t("reports.chartModeResources")}
              </button>
              <button
                type="button"
                onClick={() => setComparisonMode("traffic")}
                className={`rounded-lg px-2.5 py-1 transition ${
                  comparisonMode === "traffic"
                    ? "bg-gold-500 font-semibold text-obsidian-950"
                    : "text-slate-300 hover:bg-white/5"
                }`}
              >
                {t("reports.chartModeTraffic")}
              </button>
            </div>
          </div>

          <div dir="ltr" className="h-64 w-full">
            {comparisonData.length === 0 ? (
              <div className="flex h-full items-center justify-center text-xs text-slate-500">
                {t("details.noMetrics")}
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                {comparisonMode === "resources" ? (
                  <BarChart
                    data={comparisonData}
                    margin={{ top: 8, right: 12, left: 0, bottom: 4 }}
                  >
                    <CartesianGrid
                      stroke="rgba(255,255,255,0.05)"
                      strokeDasharray="3 3"
                    />
                    <XAxis
                      dataKey="name"
                      stroke="#94a3b8"
                      fontSize={11}
                      tickLine={false}
                    />
                    <YAxis
                      stroke="#64748b"
                      fontSize={11}
                      tickLine={false}
                      domain={[0, 100]}
                      tickFormatter={(v: number) => `${v}%`}
                    />
                    <ReferenceLine
                      y={cpuThreshold}
                      stroke="#f43f5e"
                      strokeDasharray="4 4"
                    />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#06080d",
                        borderColor: "rgba(255,255,255,0.12)",
                        borderRadius: "0.75rem",
                        fontSize: "12px",
                      }}
                      formatter={(val: number) => `${Number(val).toFixed(1)}%`}
                    />
                    <Legend wrapperStyle={{ fontSize: "11px" }} />
                    <Bar
                      dataKey="cpuAvg"
                      name={t("reports.avgCpuLegend")}
                      fill="#38bdf8"
                      radius={[4, 4, 0, 0]}
                    />
                    <Bar
                      dataKey="cpuMax"
                      name={t("reports.maxCpuLegend")}
                      fill="#0284c7"
                      radius={[4, 4, 0, 0]}
                    />
                    <Bar
                      dataKey="ramAvg"
                      name={t("reports.avgRamLegend")}
                      fill="#e2b96b"
                      radius={[4, 4, 0, 0]}
                    />
                    <Bar
                      dataKey="ramMax"
                      name={t("reports.maxRamLegend")}
                      fill="#d97706"
                      radius={[4, 4, 0, 0]}
                    />
                  </BarChart>
                ) : (
                  <BarChart
                    data={comparisonData}
                    margin={{ top: 8, right: 12, left: 10, bottom: 4 }}
                  >
                    <CartesianGrid
                      stroke="rgba(255,255,255,0.05)"
                      strokeDasharray="3 3"
                    />
                    <XAxis
                      dataKey="name"
                      stroke="#94a3b8"
                      fontSize={11}
                      tickLine={false}
                    />
                    <YAxis
                      stroke="#64748b"
                      fontSize={11}
                      tickLine={false}
                      width={64}
                      tickFormatter={(v: number) => formatBytesVolume(v)}
                    />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#06080d",
                        borderColor: "rgba(255,255,255,0.12)",
                        borderRadius: "0.75rem",
                        fontSize: "12px",
                      }}
                      formatter={(val: number) => formatBytesVolume(Number(val))}
                    />
                    <Legend wrapperStyle={{ fontSize: "11px" }} />
                    <Bar
                      dataKey="rxBytes"
                      name={t("reports.rxVolumeLegend")}
                      fill="#10b981"
                      radius={[4, 4, 0, 0]}
                    />
                    <Bar
                      dataKey="txBytes"
                      name={t("reports.txVolumeLegend")}
                      fill="#38bdf8"
                      radius={[4, 4, 0, 0]}
                    />
                  </BarChart>
                )}
              </ResponsiveContainer>
            )}
          </div>
        </LuxuryCard>

        {/* Chart 2: Time-Series Trend Over Selected Window */}
        <div className="space-y-2">
          <div className="no-print flex items-center justify-end gap-1 text-[11px]">
            <button
              type="button"
              onClick={() => setTrendMode("resources")}
              className={`rounded-lg border px-2.5 py-1 transition ${
                trendMode === "resources"
                  ? "border-gold-400/50 bg-gold-500/15 font-semibold text-gold-300"
                  : "border-white/10 bg-obsidian-900 text-slate-300 hover:bg-white/5"
              }`}
            >
              {t("reports.chartModeResources")}
            </button>
            <button
              type="button"
              onClick={() => setTrendMode("bandwidth")}
              className={`rounded-lg border px-2.5 py-1 transition ${
                trendMode === "bandwidth"
                  ? "border-gold-400/50 bg-gold-500/15 font-semibold text-gold-300"
                  : "border-white/10 bg-obsidian-900 text-slate-300 hover:bg-white/5"
              }`}
            >
              {t("details.bandwidthChart")}
            </button>
          </div>

          {trendMode === "resources" ? (
            <TelemetryAreaChart
              title={t("reports.trendChartTitle")}
              subtitle={`${periodLabel} · ${t("overview.retentionBadge")}`}
              data={timeSeriesPoints}
              timeKey="bucket"
              xAxisMode={activeRange.xAxisMode}
              emptyMessage={t("details.noMetrics")}
              yAxisFormatter={(v) => `${v}%`}
              series={[
                {
                  dataKey: "cpu_pct_avg",
                  label: t("details.cpu"),
                  color: "#38bdf8",
                  formatter: (v) => `${v.toFixed(1)}%`,
                },
                {
                  dataKey: "ram_pct_avg",
                  label: t("details.ram"),
                  color: "#e2b96b",
                  formatter: (v) => `${v.toFixed(1)}%`,
                },
                {
                  dataKey: "disk_pct_avg",
                  label: t("details.disk"),
                  color: "#a78bfa",
                  formatter: (v) => `${v.toFixed(1)}%`,
                },
              ]}
            />
          ) : (
            <TelemetryAreaChart
              title={t("reports.bandwidthTrendTitle")}
              subtitle={`${periodLabel} · ${t("overview.retentionBadge")}`}
              data={timeSeriesPoints}
              timeKey="bucket"
              xAxisMode={activeRange.xAxisMode}
              emptyMessage={t("details.noMetrics")}
              yAxisFormatter={(v) => formatBandwidthBps(v)}
              series={[
                {
                  dataKey: "net_rx_bps_avg",
                  label: t("details.rx"),
                  color: "#10b981",
                  formatter: (v) => formatBandwidthBps(v),
                },
                {
                  dataKey: "net_tx_bps_avg",
                  label: t("details.tx"),
                  color: "#38bdf8",
                  formatter: (v) => formatBandwidthBps(v),
                },
              ]}
            />
          )}
        </div>
      </div>

      {/* Detailed Server-by-Server Performance & SLA Table */}
      <LuxuryCard>
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-semibold text-slate-100">
              {t("reports.serverTableTitle")}
            </h3>
            <p className="mt-0.5 text-xs text-slate-400">
              {t("reports.serverTableSubtitle")}
            </p>
          </div>
          <span className="rounded-full border border-white/10 bg-obsidian-950 px-2.5 py-0.5 text-[11px] text-slate-300">
            {periodLabel}
          </span>
        </div>

        {(report?.servers.length ?? 0) === 0 ? (
          <div className="py-10 text-center text-xs text-slate-500">
            {t("servers.empty")}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-white/10 text-slate-400">
                  <th className="px-3 py-2.5 text-start font-medium">
                    {t("reports.colNodeInfo")}
                  </th>
                  <th className="px-3 py-2.5 text-start font-medium">
                    {t("reports.colStatus")}
                  </th>
                  <th className="px-3 py-2.5 text-start font-medium">
                    {t("reports.colSla")}
                  </th>
                  <th className="px-3 py-2.5 text-start font-medium">
                    {t("reports.colCpuAvgMax")}
                  </th>
                  <th className="px-3 py-2.5 text-start font-medium">
                    {t("reports.colRamAvgMax")}
                  </th>
                  <th className="px-3 py-2.5 text-start font-medium">
                    {t("reports.colDisk")}
                  </th>
                  <th className="px-3 py-2.5 text-start font-medium">
                    {t("reports.colTrafficTotal")}
                  </th>
                  <th className="px-3 py-2.5 text-start font-medium">
                    {t("reports.colPeakBw")}
                  </th>
                  <th className="px-3 py-2.5 text-start font-medium">
                    {t("reports.colOutagesCount")}
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.06]">
                {report?.servers.map((srv) => {
                  const isWaiting =
                    srv.status === "provisioning" && srv.sample_count === 0;
                  return (
                    <tr
                      key={srv.server_id}
                      className="transition hover:bg-white/[0.02]"
                    >
                      <td className="px-3 py-3">
                        <Link
                          to={`/servers/${srv.server_id}`}
                          className="group inline-flex items-center gap-1.5 font-semibold text-slate-100 hover:text-gold-300"
                        >
                          <span>{srv.display_name}</span>
                          <ArrowUpRight className="h-3.5 w-3.5 opacity-60 transition group-hover:opacity-100" />
                        </Link>
                        <p className="mt-0.5 font-mono text-[10px] text-slate-400">
                          {srv.slug} · {srv.vpn_type.toUpperCase()} ·{" "}
                          {srv.region.toUpperCase()}
                        </p>
                      </td>

                      <td className="px-3 py-3">
                        <StatusBadge status={srv.status} />
                      </td>

                      <td className="px-3 py-3">
                        {srv.sla_uptime_pct === null ? (
                          <span className="text-[11px] text-slate-500">
                            {t("reports.waitingForAgent")}
                          </span>
                        ) : (
                          <span
                            dir="ltr"
                            className={`font-mono font-semibold ${
                              srv.sla_uptime_pct >= 99
                                ? "text-emerald-300"
                                : srv.sla_uptime_pct >= 95
                                  ? "text-amber-300"
                                  : "text-rose-300"
                            }`}
                          >
                            {srv.sla_uptime_pct.toFixed(2)}%
                          </span>
                        )}
                      </td>

                      <td className="px-3 py-3 min-w-[130px]">
                        {isWaiting ? (
                          <span className="text-slate-500">—</span>
                        ) : (
                          <div>
                            <div
                              dir="ltr"
                              className="font-mono text-[11px] text-slate-200"
                            >
                              {srv.cpu_avg.toFixed(1)}%{" "}
                              <span className="text-slate-500">
                                / {srv.cpu_max.toFixed(1)}%
                              </span>
                            </div>
                            <div className="mt-1 h-1.5 w-24 overflow-hidden rounded-full bg-white/10">
                              <div
                                className={`h-full rounded-full ${utilBarColor(
                                  srv.cpu_max,
                                  cpuThreshold,
                                )}`}
                                style={{
                                  width: `${Math.min(100, srv.cpu_max)}%`,
                                }}
                              />
                            </div>
                          </div>
                        )}
                      </td>

                      <td className="px-3 py-3 min-w-[130px]">
                        {isWaiting ? (
                          <span className="text-slate-500">—</span>
                        ) : (
                          <div>
                            <div
                              dir="ltr"
                              className="font-mono text-[11px] text-slate-200"
                            >
                              {srv.ram_avg.toFixed(1)}%{" "}
                              <span className="text-slate-500">
                                / {srv.ram_max.toFixed(1)}%
                              </span>
                            </div>
                            <div className="mt-1 h-1.5 w-24 overflow-hidden rounded-full bg-white/10">
                              <div
                                className={`h-full rounded-full ${utilBarColor(
                                  srv.ram_max,
                                  ramThreshold,
                                )}`}
                                style={{
                                  width: `${Math.min(100, srv.ram_max)}%`,
                                }}
                              />
                            </div>
                          </div>
                        )}
                      </td>

                      <td className="px-3 py-3">
                        {isWaiting ? (
                          <span className="text-slate-500">—</span>
                        ) : (
                          <span
                            dir="ltr"
                            className={`font-mono ${
                              srv.disk_max >= diskThreshold
                                ? "font-semibold text-rose-300"
                                : "text-slate-200"
                            }`}
                          >
                            {srv.disk_max.toFixed(1)}%
                          </span>
                        )}
                      </td>

                      <td className="px-3 py-3">
                        {isWaiting ? (
                          <span className="text-slate-500">—</span>
                        ) : (
                          <div>
                            <p
                              dir="ltr"
                              className="font-mono font-semibold text-sky-300"
                            >
                              {formatBytesVolume(srv.total_bytes)}
                            </p>
                            <p
                              dir="ltr"
                              className="mt-0.5 font-mono text-[10px] text-slate-400"
                            >
                              ↓ {formatBytesVolume(srv.rx_bytes)} · ↑{" "}
                              {formatBytesVolume(srv.tx_bytes)}
                            </p>
                          </div>
                        )}
                      </td>

                      <td className="px-3 py-3">
                        {isWaiting ? (
                          <span className="text-slate-500">—</span>
                        ) : (
                          <span
                            dir="ltr"
                            className="font-mono text-slate-300"
                          >
                            {formatBandwidthBps(srv.peak_bandwidth_bps)}
                          </span>
                        )}
                      </td>

                      <td className="px-3 py-3">
                        {srv.outage_count === 0 && srv.downtime_sec === 0 ? (
                          <span className="text-[11px] text-emerald-300">
                            {t("reports.noDowntime")}
                          </span>
                        ) : (
                          <div>
                            <span
                              className={`font-semibold ${
                                srv.ongoing_outage
                                  ? "text-rose-300"
                                  : "text-amber-300"
                              }`}
                            >
                              {srv.outage_count}
                            </span>
                            <p className="mt-0.5 text-[10px] text-slate-400">
                              {formatHumanDuration(srv.downtime_sec, locale)}
                            </p>
                          </div>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </LuxuryCard>

      {/* Outages History & All-Time Peak Records */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Outages Table */}
        <LuxuryCard className="flex flex-col">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <h3 className="text-sm font-semibold text-slate-100">
                {t("reports.outagesTitle")}
              </h3>
              <span
                className={`rounded-full border px-2 py-0.5 text-[10px] font-medium ${
                  (report?.ongoing_outages ?? 0) > 0
                    ? "border-rose-400/30 bg-rose-500/10 text-rose-300"
                    : "border-emerald-400/30 bg-emerald-500/10 text-emerald-300"
                }`}
              >
                {report?.ongoing_outages ?? 0} {t("reports.ongoing")}
              </span>
            </div>

            <div className="no-print flex items-center gap-1 rounded-xl border border-white/10 bg-obsidian-950 p-1 text-[11px]">
              {(["all", "ongoing", "resolved"] as const).map((fKey) => (
                <button
                  key={fKey}
                  type="button"
                  onClick={() => setOutageFilter(fKey)}
                  className={`rounded-lg px-2 py-0.5 transition ${
                    outageFilter === fKey
                      ? "bg-gold-500 font-semibold text-obsidian-950"
                      : "text-slate-300 hover:bg-white/5"
                  }`}
                >
                  {fKey === "all"
                    ? t("reports.outageFilterAll")
                    : fKey === "ongoing"
                      ? t("reports.outageFilterOngoing")
                      : t("reports.outageFilterResolved")}
                </button>
              ))}
            </div>
          </div>

          {filteredOutages.length === 0 ? (
            <div className="flex flex-1 flex-col items-center justify-center gap-2 py-12 text-center text-xs text-slate-400">
              <CheckCircle2 className="h-6 w-6 text-emerald-400/80" />
              <p>{t("reports.noOutages")}</p>
            </div>
          ) : (
            <div className="flex-1 overflow-x-auto">
              <table className="w-full text-[11px]">
                <thead>
                  <tr className="border-b border-white/[0.07] text-slate-400">
                    <th className="px-3 py-2 text-start font-medium">
                      {t("reports.colServer")}
                    </th>
                    <th className="px-3 py-2 text-start font-medium">
                      {t("reports.colSeverity")}
                    </th>
                    <th className="px-3 py-2 text-start font-medium">
                      {t("reports.colStarted")}
                    </th>
                    <th className="px-3 py-2 text-start font-medium">
                      {t("reports.colResolved")}
                    </th>
                    <th className="px-3 py-2 text-start font-medium">
                      {t("reports.colDuration")}
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/[0.05]">
                  {filteredOutages.slice(0, 25).map((o) => (
                    <tr key={o.id} className="hover:bg-white/[0.02]">
                      <td className="px-3 py-2.5">
                        <p className="font-semibold text-slate-200">
                          {o.server_name ?? o.server_slug ?? o.server_alias ?? o.server_id}
                        </p>
                        {o.server_slug && (
                          <p className="font-mono text-[10px] text-slate-500">
                            {o.server_slug}
                          </p>
                        )}
                      </td>
                      <td className="px-3 py-2.5">
                        <StatusBadge status={o.severity} />
                      </td>
                      <td className="px-3 py-2.5 font-mono text-slate-300">
                        {formatTimestamp(o.started_at, locale, "dateTime")}
                      </td>
                      <td className="px-3 py-2.5 font-mono text-slate-300">
                        {o.resolved_at ? (
                          formatTimestamp(o.resolved_at, locale, "dateTime")
                        ) : (
                          <span className="font-sans font-semibold text-rose-300">
                            {t("reports.ongoing")}
                          </span>
                        )}
                      </td>
                      <td className="px-3 py-2.5 text-slate-300">
                        {formatHumanDuration(
                          o.effective_duration_sec ?? o.duration_sec ?? 0,
                          locale,
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </LuxuryCard>

        {/* All-Time Peak Resource Records */}
        <LuxuryCard className="flex flex-col">
          <div className="mb-4">
            <div className="flex items-center gap-2">
              <HardDrive className="h-4 w-4 text-gold-400" />
              <h3 className="text-sm font-semibold text-slate-100">
                {t("reports.resourceMaximaTitle")}
              </h3>
            </div>
            <p className="mt-1 text-[11px] text-slate-400">
              {t("reports.resourceMaximaSubtitle", { threshold: cpuThreshold })}
            </p>
          </div>

          {groupedMaxima.length === 0 ? (
            <div className="flex flex-1 items-center justify-center py-12 text-center text-xs text-slate-500">
              {t("reports.noResourceData")}
            </div>
          ) : (
            <div className="flex-1 space-y-3 overflow-y-auto">
              {groupedMaxima.slice(0, 12).map(([serverId, items]) => {
                const srvName =
                  items[0].server_name ??
                  items[0].server_slug ??
                  items[0].server_alias ??
                  serverId;
                const srvSlug = items[0].server_slug;
                const cpu = items.find((i) => i.resource === "cpu_pct");
                const ram = items.find((i) => i.resource === "ram_pct");
                const disk = items.find((i) => i.resource === "disk_pct");
                const net = items.find((i) => i.resource === "net_throughput_bps");
                const anyCrossed = items.some((i) => Boolean(i.threshold_crossed_at));
                const latestRecorded = items.reduce((prev, cur) =>
                  new Date(cur.recorded_at) > new Date(prev.recorded_at) ? cur : prev,
                );

                return (
                  <div
                    key={serverId}
                    className="rounded-xl border border-white/[0.07] bg-obsidian-950 p-3.5"
                  >
                    <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <p className="text-xs font-semibold text-slate-100">
                          {srvName}{" "}
                          {srvSlug && (
                            <span className="font-mono text-[11px] font-normal text-slate-400">
                              ({srvSlug})
                            </span>
                          )}
                        </p>
                        <p className="mt-0.5 text-[10px] text-slate-500">
                          {t("reports.colRecorded")}:{" "}
                          {formatTimestamp(latestRecorded.recorded_at, locale, "dateTime")}
                        </p>
                      </div>
                      <span
                        className={`rounded-full border px-2.5 py-0.5 text-[10px] font-medium ${
                          anyCrossed
                            ? "border-rose-400/30 bg-rose-500/10 text-rose-300"
                            : "border-emerald-400/30 bg-emerald-500/10 text-emerald-300"
                        }`}
                      >
                        {anyCrossed
                          ? t("reports.thresholdCrossed")
                          : t("reports.normal")}
                      </span>
                    </div>

                    <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 xl:grid-cols-4">
                      {[
                        {
                          label: t("reports.resourceCpu"),
                          pct: cpu?.max_value ?? null,
                          display: cpu ? `${cpu.max_value.toFixed(1)}%` : "—",
                          threshold: cpuThreshold,
                          crossedAt: cpu?.threshold_crossed_at ?? null,
                        },
                        {
                          label: t("reports.resourceRam"),
                          pct: ram?.max_value ?? null,
                          display: ram ? `${ram.max_value.toFixed(1)}%` : "—",
                          threshold: ramThreshold,
                          crossedAt: ram?.threshold_crossed_at ?? null,
                        },
                        {
                          label: t("reports.resourceDisk"),
                          pct: disk?.max_value ?? null,
                          display: disk ? `${disk.max_value.toFixed(1)}%` : "—",
                          threshold: diskThreshold,
                          crossedAt: disk?.threshold_crossed_at ?? null,
                        },
                        {
                          label: t("reports.resourceNet"),
                          pct: null,
                          display: net ? formatBandwidthBps(net.max_value) : "—",
                          threshold: 90,
                          crossedAt: net?.threshold_crossed_at ?? null,
                        },
                      ].map((m) => (
                        <div
                          key={m.label}
                          className="rounded-lg border border-white/[0.06] bg-obsidian-900 p-2.5"
                        >
                          <div className="flex items-center justify-between text-[10px]">
                            <span className="text-slate-400">{m.label}</span>
                            <span
                              className={
                                m.crossedAt ? "text-rose-300" : "text-emerald-300"
                              }
                            >
                              {m.crossedAt ? "⚠" : "✓"}
                            </span>
                          </div>
                          <div
                            dir="ltr"
                            className="mt-1 text-start font-mono text-xs font-semibold text-slate-100"
                          >
                            {m.display}
                          </div>
                          {m.pct !== null && (
                            <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-white/10">
                              <div
                                className={`h-full rounded-full ${utilBarColor(
                                  m.pct,
                                  m.threshold,
                                )}`}
                                style={{ width: `${Math.min(100, m.pct)}%` }}
                              />
                            </div>
                          )}
                          {m.crossedAt && (
                            <p className="mt-1 text-[9px] text-rose-300">
                              {formatTimestamp(m.crossedAt, locale, "shortDate")}
                            </p>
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

      {/* Telegram Report Export Box: Human Readable + Bot JSON */}
      <LuxuryCard className="no-print border-gold-400/20">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <BarChart3 className="h-4 w-4 text-gold-400" />
            <h3 className="text-sm font-semibold text-slate-100">
              {t("reports.telegramSectionTitle")}
            </h3>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="flex items-center gap-1 rounded-xl border border-white/10 bg-obsidian-950 p-1 text-xs">
              <button
                type="button"
                onClick={() => setTelegramTab("human")}
                className={`rounded-lg px-2.5 py-1 transition ${
                  telegramTab === "human"
                    ? "bg-gold-500 font-semibold text-obsidian-950"
                    : "text-slate-300 hover:bg-white/5"
                }`}
              >
                {t("reports.telegramHumanTab")}
              </button>
              <button
                type="button"
                onClick={() => setTelegramTab("json")}
                className={`rounded-lg px-2.5 py-1 transition ${
                  telegramTab === "json"
                    ? "bg-gold-500 font-semibold text-obsidian-950"
                    : "text-slate-300 hover:bg-white/5"
                }`}
              >
                {t("reports.telegramBotTab")}
              </button>
            </div>

            <button
              type="button"
              disabled={!report}
              onClick={() =>
                handleCopyText(telegramTab === "human" ? "telegram" : "json")
              }
              className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-obsidian-850 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-gold-400/40 hover:text-gold-300 disabled:opacity-50"
            >
              {copiedMode === (telegramTab === "human" ? "telegram" : "json") ? (
                <Check className="h-3.5 w-3.5 text-emerald-400" />
              ) : (
                <Copy className="h-3.5 w-3.5" />
              )}
              {copiedMode === (telegramTab === "human" ? "telegram" : "json")
                ? t("servers.copied")
                : telegramTab === "human"
                  ? t("reports.copyTelegram")
                  : t("reports.exportJson")}
            </button>
          </div>
        </div>

        {telegramTab === "human" ? (
          <pre
            dir={dir}
            className="whitespace-pre-wrap rounded-xl border border-white/10 bg-obsidian-950 p-4 text-xs leading-6 text-slate-200"
          >
            {humanTelegramText || "..."}
          </pre>
        ) : (
          <pre
            dir="ltr"
            className="max-h-96 overflow-auto rounded-xl border border-white/10 bg-obsidian-950 p-3.5 font-mono text-[11px] leading-relaxed text-slate-300"
          >
            {JSON.stringify(botJsonPayload, null, 2)}
          </pre>
        )}
      </LuxuryCard>
    </div>
  );
}
