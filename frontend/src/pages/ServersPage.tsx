import { BarChart3, KeyRound, Plus, Trash2 } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { LuxuryCard } from "../components/ui/LuxuryCard";
import { SecretVaultModal } from "../components/ui/SecretVaultModal";
import { StatusBadge, SyntheticNodeBadge } from "../components/ui/StatusBadge";
import { useAuth } from "../hooks/useAuth";
import {
  useDeleteServer,
  useRegisterServer,
  useRotateServerSecret,
  useServersList,
  useServerMetrics,
} from "../hooks/useServers";
import { useLiveTelemetry } from "../hooks/useLiveTelemetry";
import { formatBandwidthBps } from "../i18n/formatters";
import type {
  LiveTelemetryEvent,
  ServerProvisionedResponse,
  ServerRecord,
} from "../lib/types";
import { ApiError } from "../lib/api";

function avgThroughput(points: Array<{ net_rx_bps_avg: number; net_tx_bps_avg: number }>): number {
  if (points.length === 0) {
    return 0;
  }
  const total = points.reduce((acc, p) => acc + p.net_rx_bps_avg + p.net_tx_bps_avg, 0);
  return total / points.length;
}

interface ServerMetricCardProps {
  server: ServerRecord;
  liveEvent: LiveTelemetryEvent | null;
  isAdmin: boolean;
  onRotate?: (serverId: string) => Promise<void> | void;
  onDeleteRequest?: (server: ServerRecord) => void;
}

export function ServerMetricCard({
  server,
  liveEvent,
  isAdmin,
  onRotate,
  onDeleteRequest,
}: ServerMetricCardProps) {
  const { t } = useTranslation();
  const hourly = useServerMetrics(server.id, "5m", 60);
  const daily = useServerMetrics(server.id, "1h", 1440);
  const monthly = useServerMetrics(server.id, "6h", 43200);

  const hourlyPoints = hourly.data?.points ?? [];
  const dailyPoints = daily.data?.points ?? [];
  const monthlyPoints = monthly.data?.points ?? [];
  const lastBucket =
    hourlyPoints.length > 0
      ? hourlyPoints[hourlyPoints.length - 1]
      : monthlyPoints.length > 0
        ? monthlyPoints[monthlyPoints.length - 1]
        : undefined;

  const cpu = liveEvent?.cpu_pct ?? lastBucket?.cpu_pct_avg ?? 0;
  const ram = liveEvent?.ram_pct ?? lastBucket?.ram_pct_avg ?? 0;
  const disk = liveEvent?.disk_pct ?? lastBucket?.disk_pct_avg ?? 0;
  const liveBps = liveEvent
    ? liveEvent.net_rx_bps + liveEvent.net_tx_bps
    : lastBucket
      ? lastBucket.net_rx_bps_avg + lastBucket.net_tx_bps_avg
      : 0;
  const hourlyThroughput = avgThroughput(hourlyPoints);
  const dailyThroughput = avgThroughput(dailyPoints);
  const monthlyThroughput = avgThroughput(monthlyPoints);

  return (
    <LuxuryCard className="flex flex-col gap-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <span className="truncate text-sm font-semibold text-slate-100">
              {server.display_name}
            </span>
            <SyntheticNodeBadge slug={server.slug} />
          </div>
          <p dir="ltr" className="font-mono text-xs text-slate-400">
            {server.slug} · {server.opaque_alias}
          </p>
        </div>
        <StatusBadge status={server.status} />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
        <div className="rounded-xl border border-white/[0.05] bg-obsidian-950 p-2">
          <div className="flex items-center justify-between text-[10px] text-slate-400 mb-1">
            <span>{t("details.cpu")}</span>
            <span dir="ltr" className="font-mono">{cpu.toFixed(1)}%</span>
          </div>
          <div className="w-full bg-white/[0.03] rounded-full h-1.5 overflow-hidden">
            <div
              className="h-full bg-gold-500"
              style={{ width: `${Math.min(100, cpu)}%` }}
            />
          </div>
        </div>
        <div className="rounded-xl border border-white/[0.05] bg-obsidian-950 p-2">
          <div className="flex items-center justify-between text-[10px] text-slate-400 mb-1">
            <span>{t("details.ram")}</span>
            <span dir="ltr" className="font-mono">{ram.toFixed(1)}%</span>
          </div>
          <div className="w-full bg-white/[0.03] rounded-full h-1.5 overflow-hidden">
            <div
              className="h-full bg-cyber-cyan"
              style={{ width: `${Math.min(100, ram)}%` }}
            />
          </div>
        </div>
        <div className="rounded-xl border border-white/[0.05] bg-obsidian-950 p-2">
          <div className="flex items-center justify-between text-[10px] text-slate-400 mb-1">
            <span>{t("details.disk")}</span>
            <span dir="ltr" className="font-mono">{disk.toFixed(1)}%</span>
          </div>
          <div className="w-full bg-white/[0.03] rounded-full h-1.5 overflow-hidden">
            <div
              className="h-full bg-cyber-emerald"
              style={{ width: `${Math.min(100, disk)}%` }}
            />
          </div>
        </div>
      </div>

      <div className="border-t border-white/[0.05] pt-3 space-y-1">
        <div className="flex items-center justify-between text-[10px] text-slate-400">
          <span>{t("servers.liveThroughput")}</span>
          <span dir="ltr" className="font-mono">
            {formatBandwidthBps(liveBps)}
          </span>
        </div>
        <div className="flex items-center justify-between text-[10px] text-slate-400">
          <span>{t("servers.hourlyThroughput")}</span>
          <span dir="ltr" className="font-mono">
            {formatBandwidthBps(hourlyThroughput)}
          </span>
        </div>
        <div className="flex items-center justify-between text-[10px] text-slate-400">
          <span>{t("servers.dailyThroughput")}</span>
          <span dir="ltr" className="font-mono">
            {formatBandwidthBps(dailyThroughput)}
          </span>
        </div>
        <div className="flex items-center justify-between text-[10px] text-slate-400">
          <span>{t("servers.monthlyThroughput")}</span>
          <span dir="ltr" className="font-mono text-gold-400">
            {formatBandwidthBps(monthlyThroughput)}
          </span>
        </div>
      </div>

      <div className="mt-auto flex flex-wrap items-center justify-between gap-2">
        <Link
          to={`/servers/${server.id}`}
          className="inline-flex items-center gap-1 rounded-lg border border-white/10 bg-obsidian-850 px-2.5 py-1.5 text-xs text-slate-200 hover:border-gold-400/40 hover:text-gold-400"
        >
          <BarChart3 className="h-3.5 w-3.5" />
          {t("servers.inspect")}
        </Link>
        {isAdmin ? (
          <div className="flex items-center gap-1.5">
            {onRotate ? (
              <button
                type="button"
                onClick={() => void onRotate(server.id)}
                className="inline-flex items-center gap-1 rounded-lg border border-gold-400/30 bg-gold-500/10 px-2.5 py-1.5 text-xs text-gold-400 hover:bg-gold-500/20"
              >
                <KeyRound className="h-3.5 w-3.5" />
                {t("servers.rotateSecret")}
              </button>
            ) : null}
            {onDeleteRequest ? (
              <button
                type="button"
                onClick={() => onDeleteRequest(server)}
                title={t("servers.deleteNode")}
                className="inline-flex items-center gap-1 rounded-lg border border-rose-500/30 bg-rose-500/10 px-2 py-1.5 text-xs text-rose-300 hover:bg-rose-500/20"
              >
                <Trash2 className="h-3.5 w-3.5" />
                {t("servers.deleteBtnShort")}
              </button>
            ) : null}
          </div>
        ) : null}
      </div>
    </LuxuryCard>
  );
}

export function ServersPage() {
  const { t } = useTranslation();
  const { isAdmin } = useAuth();
  const { data: servers = [] } = useServersList();
  const { latestByServer } = useLiveTelemetry();
  const registerMutation = useRegisterServer();
  const rotateMutation = useRotateServerSecret();
  const deleteMutation = useDeleteServer();

  const [showModal, setShowModal] = useState(false);
  const [provisioned, setProvisioned] = useState<ServerProvisionedResponse | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<ServerRecord | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  const [displayName, setDisplayName] = useState("");
  const [slug, setSlug] = useState("");
  const [endpointHost, setEndpointHost] = useState("");
  const [region, setRegion] = useState("eu");
  const [vpnType, setVpnType] = useState<string>("pasarguard");
  const [servicesInput, setServicesInput] = useState("xray,nginx");
  const [intervalSec, setIntervalSec] = useState(10);

  const handleCreate = async (e: FormEvent) => {
    e.preventDefault();
    setFormError(null);
    try {
      const allowed_services = servicesInput
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
      const created = await registerMutation.mutateAsync({
        slug,
        display_name: displayName,
        endpoint_host: endpointHost,
        region,
        vpn_type: vpnType,
        allowed_services,
        collection_interval_sec: intervalSec,
      });
      setShowModal(false);
      setProvisioned(created);
      setDisplayName("");
      setSlug("");
      setEndpointHost("");
    } catch (err) {
      setFormError(err instanceof ApiError ? err.detail : "Failed to register server");
    }
  };

  const handleRotate = async (serverId: string) => {
    const rotated = await rotateMutation.mutateAsync(serverId);
    setProvisioned(rotated);
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    await deleteMutation.mutateAsync(deleteTarget.id);
    setDeleteTarget(null);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-100">{t("servers.title")}</h1>
          <p className="mt-1 text-xs text-slate-400">{t("servers.subtitle")}</p>
        </div>

        {isAdmin ? (
          <button
            type="button"
            onClick={() => setShowModal(true)}
            className="inline-flex items-center gap-2 rounded-xl bg-gold-500 px-4 py-2 text-xs font-semibold text-obsidian-950 transition hover:bg-gold-400"
          >
            <Plus className="h-4 w-4" />
            {t("servers.registerBtn")}
          </button>
        ) : null}
      </div>

      {servers.length === 0 ? (
        <LuxuryCard className="p-12 text-center">
          <p className="text-xs text-slate-400">{t("servers.empty")}</p>
        </LuxuryCard>
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {servers.map((srv) => (
            <ServerMetricCard
              key={srv.id}
              server={srv}
              liveEvent={latestByServer[srv.id] ?? null}
              isAdmin={isAdmin}
              onRotate={handleRotate}
              onDeleteRequest={setDeleteTarget}
            />
          ))}
        </div>
      )}

      {showModal ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
          <div className="w-full max-w-lg rounded-2xl border border-white/10 bg-obsidian-900 p-6 shadow-luxury">
            <h3 className="text-base font-semibold text-slate-100">{t("servers.modalTitle")}</h3>

            {formError ? (
              <div className="mt-3 rounded-xl border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
                {formError}
              </div>
            ) : null}

            <form onSubmit={(e) => void handleCreate(e)} className="mt-4 space-y-3.5 text-xs">
              <div>
                <label className="mb-1 block text-slate-300">{t("servers.displayName")}</label>
                <input
                  required
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  className="w-full rounded-xl border border-white/10 bg-obsidian-950 px-3 py-2 text-slate-100"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block text-slate-300">{t("servers.slug")}</label>
                  <input
                    required
                    dir="ltr"
                    placeholder="de-fra-vpn-01"
                    value={slug}
                    onChange={(e) => setSlug(e.target.value)}
                    className="w-full rounded-xl border border-white/10 bg-obsidian-950 px-3 py-2 font-mono text-slate-100"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-slate-300">{t("servers.endpointHost")}</label>
                  <input
                    required
                    dir="ltr"
                    placeholder="fra01.example.com"
                    value={endpointHost}
                    onChange={(e) => setEndpointHost(e.target.value)}
                    className="w-full rounded-xl border border-white/10 bg-obsidian-950 px-3 py-2 font-mono text-slate-100"
                  />
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="mb-1 block text-slate-300">{t("servers.region")}</label>
                  <input
                    required
                    dir="ltr"
                    value={region}
                    onChange={(e) => setRegion(e.target.value)}
                    className="w-full rounded-xl border border-white/10 bg-obsidian-950 px-3 py-2 font-mono text-slate-100"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-slate-300">{t("servers.vpnType")}</label>
                  <select
                    value={vpnType}
                    onChange={(e) => setVpnType(e.target.value)}
                    className="w-full rounded-xl border border-white/10 bg-obsidian-950 px-3 py-2 text-slate-100"
                  >
                    <option value="pasarguard">PasarGuard</option>
                    <option value="xray">Xray</option>
                    <option value="wireguard">WireGuard</option>
                    <option value="openvpn">OpenVPN</option>
                    <option value="linux">Linux</option>
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-slate-300">{t("servers.intervalSec")}</label>
                  <input
                    type="number"
                    min={5}
                    max={300}
                    dir="ltr"
                    value={intervalSec}
                    onChange={(e) => setIntervalSec(Number(e.target.value))}
                    className="w-full rounded-xl border border-white/10 bg-obsidian-950 px-3 py-2 font-mono text-slate-100"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block text-slate-300">{t("servers.allowedServices")}</label>
                <input
                  dir="ltr"
                  value={servicesInput}
                  onChange={(e) => setServicesInput(e.target.value)}
                  className="w-full rounded-xl border border-white/10 bg-obsidian-950 px-3 py-2 font-mono text-slate-100"
                />
              </div>

              <div className="flex justify-end gap-2 pt-3">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="rounded-xl border border-white/10 px-4 py-2 text-slate-300 hover:bg-white/5"
                >
                  {t("servers.cancel")}
                </button>
                <button
                  type="submit"
                  disabled={registerMutation.isPending}
                  className="rounded-xl bg-gold-500 px-4 py-2 font-semibold text-obsidian-950 hover:bg-gold-400"
                >
                  {t("servers.create")}
                </button>
              </div>
            </form>
          </div>
        </div>
      ) : null}

      {deleteTarget ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
          <div className="w-full max-w-md rounded-2xl border border-rose-500/30 bg-obsidian-900 p-6 shadow-luxury">
            <h3 className="text-base font-semibold text-slate-100">
              {t("servers.deleteConfirmTitle")}
            </h3>
            <p className="mt-2 text-xs leading-relaxed text-slate-300">
              {t("servers.deleteConfirmBody", {
                name: deleteTarget.display_name,
                slug: deleteTarget.slug,
              })}
            </p>
            <div className="mt-3 rounded-xl border border-white/10 bg-obsidian-950 p-2.5">
              <p className="mb-1 text-[10px] text-slate-400">{t("servers.uninstallAgentHint")}</p>
              <code dir="ltr" className="block overflow-x-auto font-mono text-[10px] text-amber-300">
                sudo /opt/ainguard-agent/... or: bash install.sh (Option 5)
              </code>
            </div>
            <div className="mt-5 flex justify-end gap-2 text-xs">
              <button
                type="button"
                onClick={() => setDeleteTarget(null)}
                className="rounded-xl border border-white/10 px-4 py-2 text-slate-300 hover:bg-white/5"
              >
                {t("servers.cancel")}
              </button>
              <button
                type="button"
                disabled={deleteMutation.isPending}
                onClick={() => void handleConfirmDelete()}
                className="rounded-xl bg-rose-500 px-4 py-2 font-semibold text-white hover:bg-rose-400 disabled:opacity-60"
              >
                {t("servers.confirmDeleteBtn")}
              </button>
            </div>
          </div>
        </div>
      ) : null}

      <SecretVaultModal
        provisioned={provisioned}
        onClose={() => setProvisioned(null)}
      />
    </div>
  );
}
