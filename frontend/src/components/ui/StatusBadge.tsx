import { useTranslation } from "react-i18next";

import { isSyntheticServerSlug } from "../../lib/direction";
import type { ServerStatus } from "../../lib/types";

const STATUS_STYLES: Record<ServerStatus, { dot: string; pill: string }> = {
  online: {
    dot: "bg-cyber-emerald shadow-[0_0_8px_#10B981]",
    pill: "border-cyber-emerald/30 bg-cyber-emerald/10 text-emerald-300",
  },
  provisioning: {
    dot: "bg-cyber-cyan",
    pill: "border-cyber-cyan/30 bg-cyber-cyan/10 text-sky-300",
  },
  degraded: {
    dot: "bg-cyber-amber",
    pill: "border-cyber-amber/30 bg-cyber-amber/10 text-amber-300",
  },
  offline: {
    dot: "bg-cyber-crimson",
    pill: "border-cyber-crimson/30 bg-cyber-crimson/10 text-rose-300",
  },
};

export function StatusBadge({ status }: { status: ServerStatus }) {
  const { t } = useTranslation();
  const style = STATUS_STYLES[status] ?? STATUS_STYLES.offline;
  return (
    <span
      className={`inline-flex items-center gap-2 rounded-full border px-2.5 py-0.5 text-xs font-medium ${style.pill}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${style.dot}`} />
      {t(`status.${status}`)}
    </span>
  );
}

export function SyntheticNodeBadge({ slug }: { slug: string }) {
  const { t } = useTranslation();
  if (!isSyntheticServerSlug(slug)) {
    return null;
  }
  return (
    <span className="inline-flex items-center rounded-md border border-gold-400/40 bg-gold-500/10 px-2 py-0.5 text-[11px] font-semibold tracking-wide text-gold-400">
      {t("servers.syntheticBadge")}
    </span>
  );
}
