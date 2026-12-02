import { BarChart3, KeyRound, Plus } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { LuxuryCard } from "../components/ui/LuxuryCard";
import { SecretVaultModal } from "../components/ui/SecretVaultModal";
import { StatusBadge, SyntheticNodeBadge } from "../components/ui/StatusBadge";
import { useAuth } from "../hooks/useAuth";
import {
  useRegisterServer,
  useRotateServerSecret,
  useServersList,
} from "../hooks/useServers";
import { formatTimestamp } from "../i18n/formatters";
import { ApiError } from "../lib/api";
import type {
  ServerProvisionedResponse,
  SupportedLocale,
  VpnType,
} from "../lib/types";

export function ServersPage() {
  const { t, i18n } = useTranslation();
  const locale: SupportedLocale = i18n.language === "fa" ? "fa" : "en";
  const { isAdmin } = useAuth();
  const { data: servers = [] } = useServersList();
  const registerMutation = useRegisterServer();
  const rotateMutation = useRotateServerSecret();

  const [showModal, setShowModal] = useState(false);
  const [provisioned, setProvisioned] = useState<ServerProvisionedResponse | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  const [displayName, setDisplayName] = useState("");
  const [slug, setSlug] = useState("");
  const [endpointHost, setEndpointHost] = useState("");
  const [region, setRegion] = useState("eu");
  const [vpnType, setVpnType] = useState<VpnType>("pasarguard");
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

      <LuxuryCard className="overflow-x-auto p-0">
        {servers.length === 0 ? (
          <p className="p-6 text-xs text-slate-400">{t("servers.empty")}</p>
        ) : (
          <table className="w-full text-start text-xs">
            <thead>
              <tr className="border-b border-white/[0.07] text-slate-400">
                <th className="px-5 py-3.5 text-start font-medium">{t("servers.colNode")}</th>
                <th className="px-5 py-3.5 text-start font-medium">{t("servers.colAlias")}</th>
                <th className="px-5 py-3.5 text-start font-medium">{t("servers.colStack")}</th>
                <th className="px-5 py-3.5 text-start font-medium">{t("servers.colRegion")}</th>
                <th className="px-5 py-3.5 text-start font-medium">{t("servers.colStatus")}</th>
                <th className="px-5 py-3.5 text-start font-medium">{t("servers.colLastSeen")}</th>
                <th className="px-5 py-3.5 text-end font-medium">{t("servers.colActions")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/[0.05]">
              {servers.map((srv) => (
                <tr key={srv.id} className="hover:bg-white/[0.02]">
                  <td className="px-5 py-4">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-semibold text-slate-100">{srv.display_name}</span>
                      <SyntheticNodeBadge slug={srv.slug} />
                    </div>
                    <p dir="ltr" className="mt-0.5 font-mono text-[11px] text-slate-400">
                      {srv.slug}
                    </p>
                  </td>
                  <td className="px-5 py-4">
                    <code dir="ltr" className="rounded bg-white/[0.05] px-2 py-0.5 font-mono text-[11px] text-sky-300">
                      {srv.opaque_alias}
                    </code>
                  </td>
                  <td className="px-5 py-4 font-mono uppercase text-slate-300">{srv.vpn_type}</td>
                  <td className="px-5 py-4 font-mono uppercase text-slate-300">{srv.region}</td>
                  <td className="px-5 py-4">
                    <StatusBadge status={srv.status} />
                  </td>
                  <td className="px-5 py-4 font-mono text-slate-400">
                    {formatTimestamp(srv.last_seen_at, locale)}
                  </td>
                  <td className="px-5 py-4">
                    <div className="flex items-center justify-end gap-2">
                      <Link
                        to={`/servers/${srv.id}`}
                        className="inline-flex items-center gap-1 rounded-lg border border-white/10 bg-obsidian-850 px-2.5 py-1.5 text-xs text-slate-200 hover:border-gold-400/40 hover:text-gold-400"
                      >
                        <BarChart3 className="h-3.5 w-3.5" />
                        {t("servers.inspect")}
                      </Link>
                      {isAdmin ? (
                        <button
                          type="button"
                          onClick={() => void handleRotate(srv.id)}
                          className="inline-flex items-center gap-1 rounded-lg border border-gold-400/30 bg-gold-500/10 px-2.5 py-1.5 text-xs text-gold-400 hover:bg-gold-500/20"
                        >
                          <KeyRound className="h-3.5 w-3.5" />
                          {t("servers.rotateSecret")}
                        </button>
                      ) : null}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </LuxuryCard>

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
                    onChange={(e) => setVpnType(e.target.value as VpnType)}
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

      <SecretVaultModal provisioned={provisioned} onClose={() => setProvisioned(null)} />
    </div>
  );
}
