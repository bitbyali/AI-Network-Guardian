import type { SupportedLocale } from "../lib/types";

export function formatTimestamp(
  value: string | Date | null | undefined,
  locale: SupportedLocale,
  mode: "shortTime" | "shortDate" | "dateTime" = "dateTime",
): string {
  if (!value) {
    return "—";
  }
  const date = typeof value === "string" ? new Date(value) : value;
  if (Number.isNaN(date.getTime())) {
    return "—";
  }

  if (locale === "fa") {
    const options: Intl.DateTimeFormatOptions =
      mode === "shortTime"
        ? { hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false }
        : mode === "shortDate"
          ? { month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hour12: false }
          : {
              year: "numeric",
              month: "2-digit",
              day: "2-digit",
              hour: "2-digit",
              minute: "2-digit",
              second: "2-digit",
              hour12: false,
            };
    return new Intl.DateTimeFormat("fa-IR-u-ca-persian", options).format(date);
  }

  const options: Intl.DateTimeFormatOptions =
    mode === "shortTime"
      ? { hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false }
      : mode === "shortDate"
        ? { month: "short", day: "2-digit", hour: "2-digit", minute: "2-digit", hour12: false }
        : {
            year: "numeric",
            month: "short",
            day: "2-digit",
            hour: "2-digit",
            minute: "2-digit",
            second: "2-digit",
            hour12: false,
          };
  return new Intl.DateTimeFormat("en-US", options).format(date);
}

export function formatBandwidthBps(bytesPerSec: number | null | undefined): string {
  if (bytesPerSec === null || bytesPerSec === undefined || Number.isNaN(bytesPerSec)) {
    return "0 B/s";
  }
  const units = ["B/s", "KB/s", "MB/s", "GB/s"];
  let val = Math.max(0, bytesPerSec);
  let idx = 0;
  while (val >= 1024 && idx < units.length - 1) {
    val /= 1024;
    idx += 1;
  }
  return `${val.toFixed(val >= 100 ? 0 : 1)} ${units[idx]}`;
}

export function formatBytesVolume(bytes: number | null | undefined): string {
  if (bytes === null || bytes === undefined || Number.isNaN(bytes)) {
    return "0 B";
  }
  const units = ["B", "KB", "MB", "GB", "TB"];
  let val = Math.max(0, bytes);
  let idx = 0;
  while (val >= 1024 && idx < units.length - 1) {
    val /= 1024;
    idx += 1;
  }
  return `${val.toFixed(val >= 100 ? 0 : 1)} ${units[idx]}`;
}

export function formatPercent(pct: number | null | undefined): string {
  if (pct === null || pct === undefined || Number.isNaN(pct)) {
    return "—";
  }
  return `${pct.toFixed(1)}%`;
}
