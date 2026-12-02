import type { ReactNode } from "react";

interface RtlSafeChartContainerProps {
  title: string;
  subtitle?: string;
  heightClass?: string;
  children: ReactNode;
}

/**
 * Forces `dir="ltr"` on the chart canvas container so chronological time-series X-axes,
 * SVG clipPaths, and Recharts coordinate math never invert or clip in Persian RTL mode,
 * while keeping card headers aligned with the active document direction.
 */
export function RtlSafeChartContainer({
  title,
  subtitle,
  heightClass = "h-64",
  children,
}: RtlSafeChartContainerProps) {
  return (
    <div className="rounded-2xl border border-white/[0.07] bg-obsidian-900/90 p-5 shadow-luxury">
      <div className="mb-4 text-start">
        <h3 className="text-sm font-semibold text-slate-100">{title}</h3>
        {subtitle ? <p className="mt-0.5 text-xs text-slate-400">{subtitle}</p> : null}
      </div>
      <div dir="ltr" data-testid="ltr-chart-canvas" className={`w-full ${heightClass}`}>
        {children}
      </div>
    </div>
  );
}
