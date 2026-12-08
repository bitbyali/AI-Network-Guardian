import {
  formatBandwidthBps,
  formatBytesVolume,
  formatTimestamp,
} from "../i18n/formatters";
import type {
  AnalyticalReportResponse,
  MetricBucketPoint,
  SupportedLocale,
} from "./types";

export function formatHumanDuration(
  sec: number | null | undefined,
  locale: SupportedLocale,
): string {
  if (sec === null || sec === undefined || sec <= 0) {
    return locale === "fa" ? "بدون قطعی" : "0s";
  }
  const total = Math.floor(sec);
  const days = Math.floor(total / 86400);
  const hours = Math.floor((total % 86400) / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  const seconds = total % 60;

  if (locale === "fa") {
    if (days > 0) {
      return hours > 0 ? `${days} روز و ${hours} ساعت` : `${days} روز`;
    }
    if (hours > 0) {
      return minutes > 0 ? `${hours} ساعت و ${minutes} دقیقه` : `${hours} ساعت`;
    }
    if (minutes > 0) {
      return seconds > 0 ? `${minutes} دقیقه و ${seconds} ثانیه` : `${minutes} دقیقه`;
    }
    return `${seconds} ثانیه`;
  }

  if (days > 0) return hours > 0 ? `${days}d ${hours}h` : `${days}d`;
  if (hours > 0) return minutes > 0 ? `${hours}h ${minutes}m` : `${hours}h`;
  if (minutes > 0) return seconds > 0 ? `${minutes}m ${seconds}s` : `${minutes}m`;
  return `${seconds}s`;
}

export function translateServerStatus(status: string, locale: SupportedLocale): string {
  if (locale === "fa") {
    switch (status) {
      case "online":
        return "آنلاین";
      case "provisioning":
        return "در انتظار ایجنت";
      case "degraded":
        return "دارای اختلال";
      case "offline":
        return "آفلاین";
      default:
        return status;
    }
  }
  switch (status) {
    case "online":
      return "Online";
    case "provisioning":
      return "Awaiting Agent";
    case "degraded":
      return "Degraded";
    case "offline":
      return "Offline";
    default:
      return status;
  }
}

export function buildPlainLanguageInsight(
  report: AnalyticalReportResponse,
  periodLabel: string,
  locale: SupportedLocale,
): string {
  if (report.total_servers === 0) {
    return locale === "fa"
      ? "هنوز هیچ سروری در سامانه ثبت نشده است. از بخش «سرورهای تحت پایش» اولین نود خود را اضافه کنید."
      : "No servers are registered yet. Add your first monitored node from the Monitored Nodes page.";
  }

  if (report.monitored_servers === 0 && report.provisioning_servers > 0) {
    return locale === "fa"
      ? `${report.provisioning_servers} سرور در پنل تعریف شده اما هنوز ایجنت مانیتورینگ روی آن‌ها متصل نشده است. پس از اجرای دستور نصب نود، آمار مصرف و پایداری بلافاصله اینجا نمایش داده می‌شود.`
      : `${report.provisioning_servers} server(s) are registered in the panel and awaiting agent installation. Telemetry and SLA statistics will appear as soon as the agent connects.`;
  }

  const totalTraffic = formatBytesVolume(report.total_traffic_bytes);
  const rxTraffic = formatBytesVolume(report.total_rx_bytes);
  const txTraffic = formatBytesVolume(report.total_tx_bytes);
  const downtimeStr = formatHumanDuration(report.total_downtime_sec, locale);

  if (locale === "fa") {
    const parts: string[] = [];
    parts.push(
      `در بازه «${periodLabel}»، از مجموع ${report.total_servers} سرور ثبت‌شده، ${report.online_servers} سرور آنلاین است` +
        (report.provisioning_servers > 0
          ? ` (${report.provisioning_servers} سرور در انتظار نصب ایجنت)`
          : "") +
        ` و میانگین پایداری شبکه (SLA) معادل ${report.fleet_sla_pct.toFixed(2)}% بوده است.`,
    );
    parts.push(
      `در این مدت مجموعاً ${totalTraffic} ترافیک جابه‌جا شده (${rxTraffic} دانلود و ${txTraffic} آپلود) و میانگین بار پردازنده ${report.fleet_cpu_avg.toFixed(1)}% (اوج ${report.fleet_cpu_max.toFixed(1)}%) و حافظه رم ${report.fleet_ram_avg.toFixed(1)}% (اوج ${report.fleet_ram_max.toFixed(1)}%) ثبت شده است.`,
    );
    if (report.ongoing_outages > 0) {
      parts.push(
        `⚠️ توجه: هم‌اکنون ${report.ongoing_outages} قطعی فعال وجود دارد (مجموع زمان قطعی در این بازه: ${downtimeStr}).`,
      );
    } else if (report.total_outages > 0) {
      parts.push(
        `در این بازه ${report.total_outages} مورد اختلال/قطعی رخ داده که همگی برطرف شده‌اند (مجموع توقف: ${downtimeStr}).`,
      );
    } else {
      parts.push("هیچ‌گونه قطعی یا توقف سرویسی در این بازه رخ نداده است.");
    }
    return parts.join(" ");
  }

  const enParts: string[] = [];
  enParts.push(
    `Over the past ${periodLabel}, ${report.online_servers} of ${report.total_servers} registered node(s) are online` +
      (report.provisioning_servers > 0
        ? ` (${report.provisioning_servers} awaiting agent setup)`
        : "") +
      ` with ${report.fleet_sla_pct.toFixed(2)}% fleet SLA uptime.`,
  );
  enParts.push(
    `Total transferred bandwidth reached ${totalTraffic} (${rxTraffic} downloaded / ${txTraffic} uploaded), while CPU averaged ${report.fleet_cpu_avg.toFixed(1)}% (peak ${report.fleet_cpu_max.toFixed(1)}%) and RAM averaged ${report.fleet_ram_avg.toFixed(1)}% (peak ${report.fleet_ram_max.toFixed(1)}%).`,
  );
  if (report.ongoing_outages > 0) {
    enParts.push(
      `Alert: ${report.ongoing_outages} active outage(s) require attention (total downtime: ${downtimeStr}).`,
    );
  } else if (report.total_outages > 0) {
    enParts.push(
      `${report.total_outages} outage incident(s) occurred and were resolved (total downtime: ${downtimeStr}).`,
    );
  } else {
    enParts.push("Zero outages occurred during this reporting window.");
  }
  return enParts.join(" ");
}

export function buildHumanTelegramReport(
  report: AnalyticalReportResponse,
  periodLabel: string,
  locale: SupportedLocale,
): string {
  const genTime = formatTimestamp(report.generated_at, locale, "dateTime");
  const gradeEmoji =
    report.health_grade === "healthy"
      ? "🟢"
      : report.health_grade === "warning"
        ? "🟡"
        : report.health_grade === "critical"
          ? "🔴"
          : "⚪";

  if (locale === "fa") {
    const gradeLabel =
      report.health_grade === "healthy"
        ? "پایدار و سالم"
        : report.health_grade === "warning"
          ? "نیازمند بررسی"
          : report.health_grade === "critical"
            ? "بحرانی / دارای قطعی"
            : "در انتظار ایجنت";

    const lines: string[] = [
      `📊 گزارش عملکرد سرورها — بازه ${periodLabel}`,
      `${gradeEmoji} وضعیت کلی: ${gradeLabel} | پایداری (SLA): ${report.fleet_sla_pct.toFixed(2)}%`,
      `🕒 زمان گزارش: ${genTime}`,
      "",
      `🖥 وضعیت نودها: ${report.online_servers} آنلاین | ${report.offline_servers + report.degraded_servers} مختل/آفلاین | ${report.provisioning_servers} در انتظار نصب`,
      `🌐 کل ترافیک بازه: ${formatBytesVolume(report.total_traffic_bytes)} (⬇️ دانلود ${formatBytesVolume(report.total_rx_bytes)} | ⬆️ آپلود ${formatBytesVolume(report.total_tx_bytes)})`,
      `⚡ بیشینه سرعت شبکه: ${formatBandwidthBps(report.fleet_peak_bandwidth_bps)}`,
      `🧠 میانگین منابع: CPU ${report.fleet_cpu_avg.toFixed(1)}% (اوج ${report.fleet_cpu_max.toFixed(1)}%) | RAM ${report.fleet_ram_avg.toFixed(1)}% (اوج ${report.fleet_ram_max.toFixed(1)}%)`,
      `🚨 قطعی‌ها: ${report.total_outages} مورد (${report.ongoing_outages} فعال) | زمان توقف: ${formatHumanDuration(report.total_downtime_sec, "fa")}`,
    ];

    if (report.servers.length > 0) {
      lines.push("", "📋 وضعیت تفکیکی سرورها:");
      for (const s of report.servers) {
        const icon =
          s.status === "online"
            ? "🟢"
            : s.status === "provisioning"
              ? "⚪"
              : s.status === "degraded"
                ? "🟡"
                : "🔴";
        if (s.status === "provisioning" && s.sample_count === 0) {
          lines.push(`${icon} ${s.display_name} (${s.slug}): در انتظار اتصال ایجنت`);
        } else {
          const sla = s.sla_uptime_pct !== null ? `${s.sla_uptime_pct.toFixed(1)}%` : "—";
          lines.push(
            `${icon} ${s.display_name} (${s.slug}) — آپتایم ${sla} | CPU ${s.cpu_avg.toFixed(1)}% | RAM ${s.ram_avg.toFixed(1)}% | دیسک ${s.disk_max.toFixed(0)}% | ترافیک ${formatBytesVolume(s.total_bytes)}`,
          );
        }
      }
    }
    return lines.join("\n");
  }

  const enLines: string[] = [
    `📊 Server Fleet Report — Window: ${periodLabel}`,
    `${gradeEmoji} Health: ${report.health_grade.toUpperCase()} | Fleet SLA: ${report.fleet_sla_pct.toFixed(2)}%`,
    `🕒 Generated: ${genTime}`,
    "",
    `🖥 Nodes: ${report.online_servers} online | ${report.offline_servers + report.degraded_servers} down/degraded | ${report.provisioning_servers} awaiting agent`,
    `🌐 Total Traffic: ${formatBytesVolume(report.total_traffic_bytes)} (⬇️ DL ${formatBytesVolume(report.total_rx_bytes)} | ⬆️ UL ${formatBytesVolume(report.total_tx_bytes)})`,
    `⚡ Peak Throughput: ${formatBandwidthBps(report.fleet_peak_bandwidth_bps)}`,
    `🧠 Compute Load: CPU ${report.fleet_cpu_avg.toFixed(1)}% (peak ${report.fleet_cpu_max.toFixed(1)}%) | RAM ${report.fleet_ram_avg.toFixed(1)}% (peak ${report.fleet_ram_max.toFixed(1)}%)`,
    `🚨 Outages: ${report.total_outages} (${report.ongoing_outages} active) | Downtime: ${formatHumanDuration(report.total_downtime_sec, "en")}`,
  ];

  if (report.servers.length > 0) {
    enLines.push("", "📋 Per-Server Breakdown:");
    for (const s of report.servers) {
      const icon =
        s.status === "online"
          ? "🟢"
          : s.status === "provisioning"
            ? "⚪"
            : s.status === "degraded"
              ? "🟡"
              : "🔴";
      if (s.status === "provisioning" && s.sample_count === 0) {
        enLines.push(`${icon} ${s.display_name} (${s.slug}): Awaiting agent connection`);
      } else {
        const sla = s.sla_uptime_pct !== null ? `${s.sla_uptime_pct.toFixed(1)}%` : "—";
        enLines.push(
          `${icon} ${s.display_name} (${s.slug}) — SLA ${sla} | CPU ${s.cpu_avg.toFixed(1)}% | RAM ${s.ram_avg.toFixed(1)}% | Disk ${s.disk_max.toFixed(0)}% | Traffic ${formatBytesVolume(s.total_bytes)}`,
        );
      }
    }
  }
  return enLines.join("\n");
}

function escapeCsvCell(val: string | number | null | undefined): string {
  const s = val === null || val === undefined ? "" : String(val);
  if (s.includes(",") || s.includes('"') || s.includes("\n")) {
    return `"${s.replace(/"/g, '""')}"`;
  }
  return s;
}

export function exportReportToCsv(
  report: AnalyticalReportResponse,
  periodKey: string,
  locale: SupportedLocale,
): void {
  const headers =
    locale === "fa"
      ? [
          "نام سرور",
          "شناسه (Slug)",
          "پشته VPN",
          "منطقه",
          "وضعیت",
          "آپتایم SLA (%)",
          "میانگین CPU (%)",
          "اوج CPU (%)",
          "میانگین RAM (%)",
          "اوج RAM (%)",
          "دیسک (%)",
          "حجم دانلود",
          "حجم آپلود",
          "کل ترافیک مصرفی",
          "بیشینه سرعت",
          "تعداد قطعی",
          "مدت قطعی",
          "آخرین دریافت داده",
        ]
      : [
          "Server Name",
          "Slug",
          "Stack",
          "Region",
          "Status",
          "SLA Uptime (%)",
          "Avg CPU (%)",
          "Peak CPU (%)",
          "Avg RAM (%)",
          "Peak RAM (%)",
          "Disk (%)",
          "Downloaded",
          "Uploaded",
          "Total Traffic",
          "Peak Speed",
          "Outages",
          "Downtime",
          "Last Seen",
        ];

  const rows = report.servers.map((s) => [
    s.display_name,
    s.slug,
    s.vpn_type.toUpperCase(),
    s.region.toUpperCase(),
    translateServerStatus(s.status, locale),
    s.sla_uptime_pct !== null ? s.sla_uptime_pct.toFixed(2) : "—",
    s.cpu_avg.toFixed(2),
    s.cpu_max.toFixed(2),
    s.ram_avg.toFixed(2),
    s.ram_max.toFixed(2),
    s.disk_max.toFixed(2),
    formatBytesVolume(s.rx_bytes),
    formatBytesVolume(s.tx_bytes),
    formatBytesVolume(s.total_bytes),
    formatBandwidthBps(s.peak_bandwidth_bps),
    s.outage_count,
    formatHumanDuration(s.downtime_sec, locale),
    formatTimestamp(s.last_seen_at, locale, "dateTime"),
  ]);

  const csvContent =
    "\uFEFF" +
    [headers, ...rows].map((row) => row.map(escapeCsvCell).join(",")).join("\r\n");

  const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  const dateTag = new Date().toISOString().slice(0, 10);
  a.href = url;
  a.download = `ai-network-guardian-report-${periodKey}-${dateTag}.csv`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

export async function exportReportToExcel(
  report: AnalyticalReportResponse,
  timeSeriesPoints: MetricBucketPoint[],
  periodKey: string,
  periodLabel: string,
  locale: SupportedLocale,
): Promise<void> {
  const { default: writeXlsxFile } = await import("write-excel-file/browser");
  const isFa = locale === "fa";

  const headerCell = (text: string) => ({
    type: String,
    value: text,
    fontWeight: "bold" as const,
    backgroundColor: "#1E293B",
    textColor: "#F8FAFC",
    align: "center" as const,
    height: 24,
  });

  const textCell = (text: string, align: "left" | "center" | "right" = "center") => ({
    type: String,
    value: text,
    align,
  });

  const numCell = (val: number, format = "0.00") => ({
    type: Number,
    value: Number.isFinite(val) ? val : 0,
    format,
    align: "center" as const,
  });

  // Sheet 1: Executive Summary
  const summaryData = [
    [
      {
        type: String,
        value: isFa
          ? `گزارش جامع سلامت و عملکرد سرورها (${periodLabel})`
          : `Executive Server Performance & SLA Report (${periodLabel})`,
        fontWeight: "bold" as const,
        fontSize: 13,
        backgroundColor: "#0F172A",
        textColor: "#E2B96B",
        columnSpan: 2,
        height: 28,
      },
      null,
    ],
    [
      headerCell(isFa ? "شاخص گزارش" : "Metric"),
      headerCell(isFa ? "مقدار ثبت‌شده" : "Recorded Value"),
    ],
    [
      textCell(isFa ? "زمان تولید گزارش" : "Generated At", isFa ? "right" : "left"),
      textCell(formatTimestamp(report.generated_at, locale, "dateTime")),
    ],
    [
      textCell(isFa ? "بازه زمانی گزارش" : "Reporting Window", isFa ? "right" : "left"),
      textCell(periodLabel),
    ],
    [
      textCell(isFa ? "خلاصه وضعیت" : "Executive Insight", isFa ? "right" : "left"),
      {
        type: String,
        value: buildPlainLanguageInsight(report, periodLabel, locale),
        wrap: true,
        align: isFa ? ("right" as const) : ("left" as const),
      },
    ],
    [
      textCell(isFa ? "پایداری کل ناوگان (SLA %)" : "Fleet SLA Uptime (%)", isFa ? "right" : "left"),
      textCell(`${report.fleet_sla_pct.toFixed(2)}%`),
    ],
    [
      textCell(isFa ? "تعداد کل سرورها" : "Total Registered Servers", isFa ? "right" : "left"),
      textCell(
        isFa
          ? `${report.total_servers} سرور (${report.online_servers} آنلاین، ${report.provisioning_servers} در انتظار ایجنت، ${report.offline_servers + report.degraded_servers} آفلاین/مختل)`
          : `${report.total_servers} total (${report.online_servers} online, ${report.provisioning_servers} waiting, ${report.offline_servers + report.degraded_servers} down/degraded)`,
      ),
    ],
    [
      textCell(isFa ? "کل ترافیک مصرفی در بازه" : "Total Bandwidth Transferred", isFa ? "right" : "left"),
      textCell(
        `${formatBytesVolume(report.total_traffic_bytes)} (DL: ${formatBytesVolume(report.total_rx_bytes)} | UL: ${formatBytesVolume(report.total_tx_bytes)})`,
      ),
    ],
    [
      textCell(isFa ? "بیشینه سرعت شبکه" : "Peak Network Throughput", isFa ? "right" : "left"),
      textCell(formatBandwidthBps(report.fleet_peak_bandwidth_bps)),
    ],
    [
      textCell(isFa ? "پردازنده (میانگین / اوج)" : "CPU Load (Avg / Peak)", isFa ? "right" : "left"),
      textCell(`${report.fleet_cpu_avg.toFixed(2)}% / ${report.fleet_cpu_max.toFixed(2)}%`),
    ],
    [
      textCell(isFa ? "حافظه رم (میانگین / اوج)" : "Memory Load (Avg / Peak)", isFa ? "right" : "left"),
      textCell(`${report.fleet_ram_avg.toFixed(2)}% / ${report.fleet_ram_max.toFixed(2)}%`),
    ],
    [
      textCell(isFa ? "قطعی‌ها و مجموع زمان توقف" : "Outages & Total Downtime", isFa ? "right" : "left"),
      textCell(
        isFa
          ? `${report.total_outages} رخداد (${report.ongoing_outages} فعال) — ${formatHumanDuration(report.total_downtime_sec, locale)}`
          : `${report.total_outages} incidents (${report.ongoing_outages} ongoing) — ${formatHumanDuration(report.total_downtime_sec, locale)}`,
      ),
    ],
  ];

  // Sheet 2: Per-Server Breakdown
  const serversHeader = isFa
    ? [
        "نام سرور",
        "شناسه (Slug)",
        "نوع سرویس",
        "منطقه",
        "وضعیت",
        "پایداری SLA (%)",
        "میانگین CPU (%)",
        "اوج CPU (%)",
        "میانگین RAM (%)",
        "اوج RAM (%)",
        "دیسک (%)",
        "دانلود",
        "آپلود",
        "کل ترافیک",
        "بیشینه سرعت",
        "تعداد قطعی",
        "مدت قطعی",
        "آخرین تماس",
      ]
    : [
        "Server Name",
        "Slug",
        "Stack",
        "Region",
        "Status",
        "SLA Uptime (%)",
        "Avg CPU (%)",
        "Peak CPU (%)",
        "Avg RAM (%)",
        "Peak RAM (%)",
        "Disk (%)",
        "Downloaded",
        "Uploaded",
        "Total Traffic",
        "Peak Speed",
        "Outages",
        "Downtime",
        "Last Seen",
      ];

  const serversData = [
    serversHeader.map(headerCell),
    ...report.servers.map((s) => [
      textCell(s.display_name, isFa ? "right" : "left"),
      textCell(s.slug),
      textCell(s.vpn_type.toUpperCase()),
      textCell(s.region.toUpperCase()),
      {
        type: String,
        value: translateServerStatus(s.status, locale),
        fontWeight: "bold" as const,
        textColor:
          s.status === "online"
            ? "#059669"
            : s.status === "offline"
              ? "#DC2626"
              : "#D97706",
        align: "center" as const,
      },
      s.sla_uptime_pct !== null ? numCell(s.sla_uptime_pct) : textCell("—"),
      numCell(s.cpu_avg),
      numCell(s.cpu_max),
      numCell(s.ram_avg),
      numCell(s.ram_max),
      numCell(s.disk_max),
      textCell(formatBytesVolume(s.rx_bytes)),
      textCell(formatBytesVolume(s.tx_bytes)),
      textCell(formatBytesVolume(s.total_bytes)),
      textCell(formatBandwidthBps(s.peak_bandwidth_bps)),
      numCell(s.outage_count, "0"),
      textCell(formatHumanDuration(s.downtime_sec, locale)),
      textCell(formatTimestamp(s.last_seen_at, locale, "dateTime")),
    ]),
  ];

  // Sheet 3: Outage Log
  const outagesHeader = isFa
    ? ["نام سرور", "شناسه", "نوع اختلال", "زمان شروع", "زمان رفع", "مدت قطعی"]
    : ["Server Name", "Slug", "Severity", "Started At", "Resolved At", "Duration"];

  const outagesData = [
    outagesHeader.map(headerCell),
    ...(report.outages.length > 0
      ? report.outages.map((o) => [
          textCell(o.server_name ?? o.server_slug ?? o.server_alias ?? o.server_id),
          textCell(o.server_slug ?? o.server_alias ?? "—"),
          textCell(translateServerStatus(o.severity, locale)),
          textCell(formatTimestamp(o.started_at, locale, "dateTime")),
          textCell(
            o.resolved_at
              ? formatTimestamp(o.resolved_at, locale, "dateTime")
              : isFa
                ? "همچنان فعال"
                : "Ongoing",
          ),
          textCell(
            formatHumanDuration(o.effective_duration_sec ?? o.duration_sec ?? 0, locale),
          ),
        ])
      : [
          [
            textCell(
              isFa
                ? "هیچ قطعی در این بازه ثبت نشده است."
                : "No outages recorded in this window.",
            ),
            null,
            null,
            null,
            null,
            null,
          ],
        ]),
  ];

  // Sheet 4: Historical Time-Series Trend
  const trendHeader = isFa
    ? ["زمان", "میانگین CPU (%)", "میانگین RAM (%)", "میانگین دیسک (%)", "سرعت دانلود", "سرعت آپلود"]
    : ["Timestamp", "Avg CPU (%)", "Avg RAM (%)", "Avg Disk (%)", "Download Speed", "Upload Speed"];

  const trendData = [
    trendHeader.map(headerCell),
    ...(timeSeriesPoints.length > 0
      ? timeSeriesPoints.map((pt) => [
          textCell(formatTimestamp(pt.bucket, locale, "dateTime")),
          numCell(pt.cpu_pct_avg),
          numCell(pt.ram_pct_avg),
          numCell(pt.disk_pct_avg),
          textCell(formatBandwidthBps(pt.net_rx_bps_avg)),
          textCell(formatBandwidthBps(pt.net_tx_bps_avg)),
        ])
      : [
          [
            textCell(isFa ? "داده‌ای در این بازه موجود نیست" : "No time-series points in window"),
            null,
            null,
            null,
            null,
            null,
          ],
        ]),
  ];

  const dateTag = new Date().toISOString().slice(0, 10);
  await writeXlsxFile(
    [
      {
        sheet: isFa ? "خلاصه مدیریتی" : "Executive Summary",
        rightToLeft: isFa,
        columns: [{ width: 30 }, { width: 78 }],
        data: summaryData,
      },
      {
        sheet: isFa ? "عملکرد سرورها" : "Servers Performance",
        rightToLeft: isFa,
        columns: [
          { width: 22 },
          { width: 18 },
          { width: 14 },
          { width: 10 },
          { width: 16 },
          { width: 15 },
          { width: 15 },
          { width: 14 },
          { width: 15 },
          { width: 14 },
          { width: 12 },
          { width: 14 },
          { width: 14 },
          { width: 15 },
          { width: 15 },
          { width: 12 },
          { width: 18 },
          { width: 22 },
        ],
        data: serversData,
      },
      {
        sheet: isFa ? "تاریخچه قطعی‌ها" : "Outages",
        rightToLeft: isFa,
        columns: [
          { width: 22 },
          { width: 18 },
          { width: 16 },
          { width: 24 },
          { width: 24 },
          { width: 20 },
        ],
        data: outagesData,
      },
      {
        sheet: isFa ? "روند زمانی" : "Time Series",
        rightToLeft: isFa,
        columns: [
          { width: 24 },
          { width: 16 },
          { width: 16 },
          { width: 16 },
          { width: 18 },
          { width: 18 },
        ],
        data: trendData,
      },
    ],
    {
      fontFamily: isFa ? "Tahoma" : "Calibri",
      fontSize: 11,
    },
  ).toFile(`ai-network-guardian-report-${periodKey}-${dateTag}.xlsx`);
}
