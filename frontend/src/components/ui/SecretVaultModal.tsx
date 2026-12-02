import { Check, Copy, KeyRound, ShieldAlert } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import type { ServerProvisionedResponse } from "../../lib/types";

interface SecretVaultModalProps {
  provisioned: ServerProvisionedResponse | null;
  onClose: () => void;
}

export function SecretVaultModal({ provisioned, onClose }: SecretVaultModalProps) {
  const { t } = useTranslation();
  const [copied, setCopied] = useState(false);

  if (!provisioned) {
    return null;
  }

  const envSnippet = [
    "# chmod 0600 /etc/ainguard/agent.env",
    `AINGUARD_BACKEND_URL=${window.location.origin}`,
    `AINGUARD_SERVER_ID=${provisioned.server.id}`,
    `AINGUARD_AGENT_TOKEN=${provisioned.agent_token}`,
    `AINGUARD_INTERVAL_SEC=${provisioned.server.collection_interval_sec}`,
    "AINGUARD_ALLOWED_PORTS=443,8443",
    `AINGUARD_ALLOWED_SERVICES=${provisioned.server.allowed_services.join(",")}`,
  ].join("\n");

  const handleCopy = async () => {
    await navigator.clipboard.writeText(provisioned.agent_token);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
      <div className="w-full max-w-xl rounded-2xl border border-gold-400/30 bg-obsidian-900 p-6 shadow-luxury">
        <div className="flex items-center gap-3 text-gold-400">
          <KeyRound className="h-5 w-5 shrink-0" />
          <h3 className="text-lg font-semibold">{t("servers.vaultTitle")}</h3>
        </div>

        <div className="mt-4 flex items-start gap-2.5 rounded-xl border border-amber-500/30 bg-amber-500/10 p-3.5 text-xs text-amber-200">
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
          <p>{t("servers.vaultWarning")}</p>
        </div>

        <div className="mt-4">
          <div className="flex items-center justify-between gap-2 rounded-xl border border-white/10 bg-obsidian-950 p-3" dir="ltr">
            <code className="truncate font-mono text-xs text-emerald-300">
              {provisioned.agent_token}
            </code>
            <button
              type="button"
              onClick={() => void handleCopy()}
              className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-gold-400/40 bg-gold-500/15 px-3 py-1.5 text-xs font-medium text-gold-400 hover:bg-gold-500/25"
            >
              {copied ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
              {copied ? t("servers.copied") : t("servers.copyToken")}
            </button>
          </div>
        </div>

        <div className="mt-4">
          <p className="mb-1.5 text-xs font-medium text-slate-400">
            {t("servers.envSnippetLabel")}
          </p>
          <pre
            dir="ltr"
            className="overflow-x-auto rounded-xl border border-white/10 bg-obsidian-950 p-3.5 font-mono text-[11px] leading-relaxed text-slate-300"
          >
            {envSnippet}
          </pre>
        </div>

        <div className="mt-6 flex justify-end">
          <button
            type="button"
            onClick={onClose}
            className="rounded-xl bg-gold-500 px-4 py-2 text-sm font-semibold text-obsidian-950 hover:bg-gold-400"
          >
            {t("servers.closeVault")}
          </button>
        </div>
      </div>
    </div>
  );
}
