import { Bot, CheckCircle2, Cpu, Shield, Sparkles } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import { LuxuryCard } from "../components/ui/LuxuryCard";
import { useAssistantAnalyze } from "../hooks/usePhase2";
import { useServersList } from "../hooks/useServers";
import { ApiError } from "../lib/api";
import type {
  AssistantAnalysisResponse,
  FocusTopic,
  SupportedLocale,
} from "../lib/types";

const FOCUS_OPTIONS: FocusTopic[] = [
  "root_cause",
  "mitigation",
  "capacity",
  "executive_summary",
];

export function AssistantPage() {
  const { t, i18n } = useTranslation();
  const locale: SupportedLocale = i18n.language === "fa" ? "fa" : "en";

  const { data: servers = [] } = useServersList();
  const [selectedId, setSelectedId] = useState<string>("");
  const [focus, setFocus] = useState<FocusTopic>("root_cause");
  const [analysis, setAnalysis] = useState<AssistantAnalysisResponse | null>(null);
  const [errMsg, setErrMsg] = useState<string | null>(null);

  const analyzeMutation = useAssistantAnalyze();
  const activeServerId = selectedId || servers[0]?.id;

  const handleAnalyze = async () => {
    if (!activeServerId) return;
    setErrMsg(null);
    try {
      const res = await analyzeMutation.mutateAsync({
        server_id: activeServerId,
        locale,
        focus,
      });
      setAnalysis(res);
    } catch (err) {
      setErrMsg(err instanceof ApiError ? err.detail : "Assistant synthesis failed");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-100">{t("assistant.title")}</h1>
        <p className="mt-1 text-xs text-slate-400">{t("assistant.subtitle")}</p>
      </div>

      <LuxuryCard className="flex flex-wrap items-end gap-4">
        <div className="min-w-[220px] flex-1">
          <label className="mb-1.5 block text-xs text-slate-400">
            {t("network.selectNode")}
          </label>
          <select
            value={activeServerId ?? ""}
            onChange={(e) => setSelectedId(e.target.value)}
            className="w-full rounded-xl border border-white/10 bg-obsidian-950 px-3.5 py-2.5 text-xs text-slate-100"
          >
            {servers.map((s) => (
              <option key={s.id} value={s.id}>
                {s.display_name} ({s.opaque_alias})
              </option>
            ))}
          </select>
        </div>

        <div className="min-w-[220px] flex-1">
          <label className="mb-1.5 block text-xs text-slate-400">
            {t("assistant.focusLabel")}
          </label>
          <select
            value={focus}
            onChange={(e) => setFocus(e.target.value as FocusTopic)}
            className="w-full rounded-xl border border-white/10 bg-obsidian-950 px-3.5 py-2.5 text-xs text-slate-100"
          >
            {FOCUS_OPTIONS.map((f) => (
              <option key={f} value={f}>
                {t(`assistant.focus_${f}`)}
              </option>
            ))}
          </select>
        </div>

        <button
          type="button"
          disabled={!activeServerId || analyzeMutation.isPending}
          onClick={() => void handleAnalyze()}
          className="inline-flex items-center gap-2 rounded-xl bg-gold-500 px-5 py-2.5 text-xs font-semibold text-obsidian-950 transition hover:bg-gold-400 disabled:opacity-50"
        >
          <Sparkles className="h-4 w-4" />
          {analyzeMutation.isPending ? t("assistant.running") : t("assistant.runBtn")}
        </button>
      </LuxuryCard>

      {errMsg ? (
        <div className="rounded-xl border border-rose-500/35 bg-rose-500/10 px-4 py-3 text-xs text-rose-300">
          {errMsg}
        </div>
      ) : null}

      {analysis ? (
        <div className="space-y-4">
          <LuxuryCard className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap items-center gap-2.5">
                <Bot className="h-5 w-5 text-gold-400" />
                <span
                  data-testid="assistant-provider-badge"
                  className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium ${
                    analysis.provider === "gemini"
                      ? "border-sky-400/35 bg-sky-500/15 text-sky-300"
                      : "border-emerald-400/35 bg-emerald-500/15 text-emerald-300"
                  }`}
                >
                  <Cpu className="h-3.5 w-3.5" />
                  {analysis.provider === "gemini"
                    ? t("assistant.providerGemini")
                    : t("assistant.providerFallback")}
                </span>

                <span
                  dir="ltr"
                  className="inline-flex items-center gap-1.5 rounded-full border border-gold-400/35 bg-gold-500/10 px-3 py-1 font-mono text-xs text-gold-400"
                >
                  <Shield className="h-3.5 w-3.5" />
                  {t("assistant.aliasBadge")}: {analysis.anonymized_alias}
                </span>
              </div>

              <span className="rounded-lg border border-white/15 bg-white/[0.06] px-2.5 py-1 font-mono text-xs uppercase text-slate-200">
                Risk: {analysis.risk_level}
              </span>
            </div>

            <div>
              <h3 className="mb-1.5 text-sm font-semibold text-slate-100">
                {t("assistant.summaryTitle")}
              </h3>
              <p className="text-xs leading-relaxed text-slate-200">{analysis.summary}</p>
            </div>
          </LuxuryCard>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <LuxuryCard className="space-y-3">
              <h3 className="text-sm font-semibold text-amber-300">
                {t("assistant.causesTitle")}
              </h3>
              <ul className="space-y-2 text-xs leading-relaxed text-slate-300">
                {analysis.probable_causes.map((c, idx) => (
                  <li key={idx} className="flex items-start gap-2">
                    <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-amber-400" />
                    <span>{c}</span>
                  </li>
                ))}
              </ul>
            </LuxuryCard>

            <LuxuryCard className="space-y-3">
              <h3 className="text-sm font-semibold text-emerald-300">
                {t("assistant.recsTitle")}
              </h3>
              <ul className="space-y-2 text-xs leading-relaxed text-slate-300">
                {analysis.safe_recommendations.map((rec, idx) => (
                  <li key={idx} className="flex items-start gap-2">
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                    <span>{rec}</span>
                  </li>
                ))}
              </ul>
            </LuxuryCard>
          </div>
        </div>
      ) : null}
    </div>
  );
}
