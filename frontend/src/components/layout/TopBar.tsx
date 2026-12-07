import { Globe, LogOut, Menu, Radio, ShieldCheck } from "lucide-react";
import { useTranslation } from "react-i18next";

import { useAuth } from "../../hooks/useAuth";
import { useLiveTelemetry } from "../../hooks/useLiveTelemetry";

interface TopBarProps {
  /** Opens/closes the mobile navigation drawer. */
  menuToggle?: () => void;
  /** Whether the mobile drawer is currently open (drives `aria-expanded`). */
  menuIsOpen?: boolean;
}

export function TopBar({ menuToggle, menuIsOpen = false }: TopBarProps) {
  const { t, i18n } = useTranslation();
  const { user, logout } = useAuth();
  const { connectionState } = useLiveTelemetry();

  const toggleLocale = () => {
    const next = i18n.language === "fa" ? "en" : "fa";
    void i18n.changeLanguage(next);
  };

  const sseBadge =
    connectionState === "connected"
      ? {
          text: t("topbar.sseConnected"),
          cls: "border-cyber-emerald/30 bg-cyber-emerald/10 text-emerald-300",
          dot: "bg-cyber-emerald animate-pulse",
        }
      : connectionState === "reconnecting"
        ? {
            text: t("topbar.sseReconnecting"),
            cls: "border-cyber-amber/30 bg-cyber-amber/10 text-amber-300",
            dot: "bg-cyber-amber animate-pulse",
          }
        : {
            text: t("topbar.sseOffline"),
            cls: "border-white/10 bg-white/5 text-slate-400",
            dot: "bg-slate-500",
          };

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-white/[0.06] bg-obsidian-950/85 px-6 backdrop-blur-md">
      <div className="flex items-center gap-3">
        {menuToggle && (
          <button
            type="button"
            onClick={menuToggle}
            data-testid="mobile-menu-btn"
            aria-label={menuIsOpen ? t("mobile.closeMenu") : t("mobile.openMenu")}
            aria-expanded={menuIsOpen}
            className="lg:hidden inline-flex items-center justify-center rounded-xl border border-white/10 bg-obsidian-850 px-3 py-1.5 text-slate-200 transition hover:border-gold-400/40 hover:text-gold-400"
          >
            <Menu className="h-4 w-4" />
          </button>
        )}

        <span
          className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium ${sseBadge.cls}`}
        >
          <Radio className="h-3.5 w-3.5" />
          <span className={`h-1.5 w-1.5 rounded-full ${sseBadge.dot}`} />
          {sseBadge.text}
        </span>
      </div>

      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={toggleLocale}
          data-testid="locale-toggle-btn"
          className="inline-flex items-center gap-1.5 rounded-xl border border-white/10 bg-obsidian-850 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-gold-400/40 hover:text-gold-400"
        >
          <Globe className="h-3.5 w-3.5 text-gold-400" />
          {t("topbar.switchLang")}
        </button>

        {user ? (
          <div className="hidden items-center gap-2 rounded-xl border border-white/[0.08] bg-obsidian-900 px-3 py-1.5 text-xs sm:flex">
            <ShieldCheck className="h-3.5 w-3.5 text-gold-400" />
            <span className="font-medium text-slate-200">{user.username}</span>
            <span className="rounded bg-gold-500/15 px-1.5 py-0.5 font-mono text-[10px] uppercase text-gold-400">
              {user.role}
            </span>
          </div>
        ) : null}

        <button
          type="button"
          onClick={() => void logout()}
          data-testid="logout-btn"
          className="inline-flex items-center gap-1.5 rounded-xl border border-rose-500/25 bg-rose-500/10 px-3 py-1.5 text-xs font-medium text-rose-300 transition hover:bg-rose-500/20"
        >
          <LogOut className="h-3.5 w-3.5" />
          <span className="hidden sm:inline">{t("topbar.logout")}</span>
        </button>
      </div>
    </header>
  );
}
