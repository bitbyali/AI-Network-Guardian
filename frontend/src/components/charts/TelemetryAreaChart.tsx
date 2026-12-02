import { useTranslation } from "react-i18next";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { formatTimestamp } from "../../i18n/formatters";
import type { SupportedLocale } from "../../lib/types";
import { RtlSafeChartContainer } from "./RtlSafeChartContainer";

export interface SeriesConfig {
  dataKey: string;
  label: string;
  color: string;
  formatter?: (val: number) => string;
}

interface TelemetryAreaChartProps<T extends object> {
  title: string;
  data: T[];
  timeKey: keyof T & string;
  series: SeriesConfig[];
  emptyMessage: string;
}

export function TelemetryAreaChart<T extends object>({
  title,
  data,
  timeKey,
  series,
  emptyMessage,
}: TelemetryAreaChartProps<T>) {
  const { i18n } = useTranslation();
  const locale: SupportedLocale = i18n.language === "fa" ? "fa" : "en";
  const tooltipDir = locale === "fa" ? "rtl" : "ltr";

  return (
    <RtlSafeChartContainer title={title}>
      {data.length === 0 ? (
        <div className="flex h-full items-center justify-center text-xs text-slate-500">
          {emptyMessage}
        </div>
      ) : (
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
            <defs>
              {series.map((s) => (
                <linearGradient
                  key={s.dataKey}
                  id={`grad-${s.dataKey}`}
                  x1="0"
                  y1="0"
                  x2="0"
                  y2="1"
                >
                  <stop offset="5%" stopColor={s.color} stopOpacity={0.32} />
                  <stop offset="95%" stopColor={s.color} stopOpacity={0.0} />
                </linearGradient>
              ))}
            </defs>
            <CartesianGrid stroke="rgba(255,255,255,0.05)" strokeDasharray="3 3" />
            <XAxis
              dataKey={timeKey}
              tickFormatter={(val: string) => formatTimestamp(val, locale, "shortTime")}
              stroke="#64748b"
              fontSize={11}
              tickLine={false}
            />
            <YAxis stroke="#64748b" fontSize={11} tickLine={false} width={46} />
            <Tooltip
              content={({ active, payload, label }) => {
                if (!active || !payload || payload.length === 0) {
                  return null;
                }
                return (
                  <div
                    dir={tooltipDir}
                    className="rounded-xl border border-white/10 bg-obsidian-950/95 px-3.5 py-2.5 text-xs shadow-xl"
                  >
                    <p className="mb-1.5 font-mono text-[11px] text-slate-400">
                      {formatTimestamp(String(label ?? ""), locale, "dateTime")}
                    </p>
                    <div className="space-y-1">
                      {payload.map((entry) => {
                        const cfg = series.find((s) => s.dataKey === entry.dataKey);
                        const rawVal = Number(entry.value ?? 0);
                        const formatted = cfg?.formatter
                          ? cfg.formatter(rawVal)
                          : rawVal.toFixed(1);
                        return (
                          <div
                            key={String(entry.dataKey)}
                            className="flex items-center justify-between gap-4"
                          >
                            <span className="text-slate-300">{cfg?.label ?? entry.name}</span>
                            <span
                              dir="ltr"
                              className="font-mono font-semibold tabular-nums"
                              style={{ color: cfg?.color ?? "#e2e8f0" }}
                            >
                              {formatted}
                            </span>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                );
              }}
            />
            {series.map((s) => (
              <Area
                key={s.dataKey}
                type="monotone"
                dataKey={s.dataKey}
                name={s.label}
                stroke={s.color}
                strokeWidth={2}
                fill={`url(#grad-${s.dataKey})`}
                isAnimationActive={false}
              />
            ))}
          </AreaChart>
        </ResponsiveContainer>
      )}
    </RtlSafeChartContainer>
  );
}
