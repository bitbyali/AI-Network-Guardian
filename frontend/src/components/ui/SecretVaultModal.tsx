import { Check, Copy, KeyRound, ShieldAlert, Terminal } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import type { ServerProvisionedResponse } from "../../lib/types";

interface SecretVaultModalProps {
  provisioned: ServerProvisionedResponse | null;
  onClose: () => void;
}

const NODE_INSTALL_CMD =
  "curl -fsSL https://raw.githubusercontent.com/bitbyali/AI-Network-Guardian/main/scripts/install-node.sh -o install-node.sh && sudo bash install-node.sh";

export function SecretVaultModal({ provisioned, onClose }: SecretVaultModalProps) {
  const { t } = useTranslation();
  const [copiedField, setCopiedField] = useState<string | null>(null);

  if (!provisioned) {
    return null;
  }

  const panelUrl = window.location.origin;

  const copyValue = async (key: string, val: string) => {
    await navigator.clipboard.writeText(val);
    setCopiedField(key);
    setTimeout(() => setCopiedField(null), 2000);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
      <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl border border-gold-400/30 bg-obsidian-900 p-6 shadow-luxury">
        <div className="flex items-center gap-3 text-gold-400">
          <KeyRound className="h-5 w-5 shrink-0" />
          <h3 className="text-lg font-semibold">{t("servers.vaultTitle")}</h3>
        </div>

        <div className="mt-4 flex items-start gap-2.5 rounded-xl border border-amber-500/30 bg-amber-500/10 p-3.5 text-xs text-amber-200">
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
          <p>{t("servers.vaultWarning")}</p>
        </div>

        {/* Step 1: Run 1-line installer on target node */}
        <div className="mt-4 space-y-1.5">
          <div className="flex items-center justify-between gap-2">
            <p className="flex items-center gap-1.5 text-xs font-semibold text-slate-200">
              <Terminal className="h-3.5 w-3.5 text-gold-400" />
              {t("servers.step1InstallCmd")}
            </p>
            <button
              type="button"
              onClick={() => void copyValue("cmd", NODE_INSTALL_CMD)}
              className="inline-flex items-center gap-1 rounded-lg border border-gold-400/40 bg-gold-500/15 px-2.5 py-1 text-[11px] font-medium text-gold-400 hover:bg-gold-500/25"
            >
              {copiedField === "cmd" ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
              {copiedField === "cmd" ? t("servers.copied") : t("servers.copyCmd")}
            </button>
          </div>
          <pre
            dir="ltr"
            className="overflow-x-auto rounded-xl border border-white/10 bg-obsidian-950 p-3 font-mono text-[11px] text-sky-300"
          >
            {NODE_INSTALL_CMD}
          </pre>
        </div>

        {/* Step 2: Paste Panel URL, UUID, and Agent Token */}
        <div className="mt-4 space-y-2.5">
          <p className="text-xs font-semibold text-slate-200">{t("servers.step2PasteValues")}</p>

          {[
            { key: "url", label: "Main Panel URL", value: panelUrl, color: "text-slate-200" },
            { key: "uuid", label: "Node Server UUID", value: provisioned.server.id, color: "text-sky-300" },
            { key: "tok", label: "Agent Token", value: provisioned.agent_token, color: "text-emerald-300" },
          ].map((item) => (
            <div
              key={item.key}
              className="flex items-center justify-between gap-2 rounded-xl border border-white/10 bg-obsidian-950 px-3 py-2"
              dir="ltr"
            >
              <div className="min-w-0">
                <p className="text-[10px] text-slate-400">{item.label}</p>
                <code className={`block truncate font-mono text-xs ${item.color}`}>
                  {item.value}
                </code>
              </div>
              <button
                type="button"
                onClick={() => void copyValue(item.key, item.value)}
                className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-white/10 bg-obsidian-900 px-2.5 py-1.5 text-xs text-slate-200 hover:border-gold-400/40 hover:text-gold-400"
              >
                {copiedField === item.key ? <Check className="h-3.5 w-3.5 text-cyber-emerald" /> : <Copy className="h-3.5 w-3.5" />}
                {copiedField === item.key ? t("servers.copied") : t("servers.copyToken")}
              </button>
            </div>
          ))}
        </div>

        <p className="mt-3 text-[11px] leading-relaxed text-slate-400">
          {t("servers.autoRegisterTip")}
        </p>

        <div className="mt-5 flex justify-end">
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
