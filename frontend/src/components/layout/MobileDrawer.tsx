import { LogOut, Menu, X } from "lucide-react";
import { useEffect, useRef } from "react";
import { useLocation, NavLink } from "react-router-dom";
import { useTranslation } from "react-i18next";

import { useAuth } from "../../hooks/useAuth";
import { NAV_ITEMS } from "./navItems";

interface MobileDrawerProps {
  isOpen: boolean;
  onClose: () => void;
}

/**
 * Mobile navigation drawer.
 *
 * - Slides in from the left in LTR and from the right in RTL (fa), driven by
 *   the `<html dir>` attribute that i18n config sets.
 * * Closes on route change, backdrop click, and the Esc key.
 * - Desktop layout (the persistent sidebar in AppShell) is untouched; the
 *   hamburger button that opens this drawer is hidden above the `lg` breakpoint.
 */
export function MobileDrawer({ isOpen, onClose }: MobileDrawerProps) {
  const { t } = useTranslation();
  const { user, logout } = useAuth();
  const location = useLocation();

  // Direction follows the document dir set by src/i18n/config.ts (ltr/rtl).
  const dir = (document.documentElement.dir || "ltr") as "rtl" | "ltr";
  const isRtl = dir === "rtl";

  const wasOpen = useRef(false);
  const openedAt = useRef<string | null>(null);

  // Remember the route that was active when the drawer was opened, then close
  // the drawer only when the user navigates to a *different* route. This avoids
  // closing the drawer on the very render where the user just opened it.
  useEffect(() => {
    const justOpened = isOpen && !wasOpen.current;
    if (justOpened) {
      openedAt.current = location.pathname;
    }
    wasOpen.current = isOpen;

    if (
      isOpen &&
      openedAt.current !== null &&
      location.pathname !== openedAt.current
    ) {
      onClose();
    }
  }, [isOpen, location.pathname, onClose]);

  // Close on the Esc key while the drawer is open.
  useEffect(() => {
    if (!isOpen) {
      return undefined;
    }
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        onClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [isOpen, onClose]);

  // Lock background scrolling while the drawer is open.
  useEffect(() => {
    if (!isOpen) {
      return undefined;
    }
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = "";
    };
  }, [isOpen]);

  const handleLogout = async () => {
    await onClose();
    await logout();
  };

  return (
    <>
      {isOpen && (
        <>
          <div
            data-testid="mobile-drawer-overlay"
            onClick={onClose}
            aria-hidden="true"
            touch-action="none"
            className="fixed inset-0 z-39 bg-black/70 backdrop-blur-sm transition-opacity duration-300"
          />
          <nav
            data-testid="mobile-drawer"
            dir={dir}
            aria-label={t("mobile.menu")}
            className={`
              fixed z-40 flex h-full w-72 flex-col border border-white/[0.06] bg-obsidian-900/95 backdrop-blur-md text-slate-100 shadow-lg
              transform transition-transform duration-300 ease-in-out
              top-0 inset-y-0
              ${isOpen ? "translate-x-0" : isRtl ? "translate-x-full" : "-translate-x-full"}
              ${isRtl ? "right-0 border-l" : "left-0 border-r"}
            `}
          >
            <button
              type="button"
              onClick={onClose}
              aria-label={t("mobile.closeMenu")}
              data-testid="mobile-drawer-close-btn"
              className={`
                absolute z-50 rounded-xl border border-white/10 bg-obsidian-850 px-2 py-1.5 text-slate-300
                transition hover:bg-white/[0.08] hover:text-white
                top-4 ${isRtl ? "left-4" : "right-4"}
              `}
            >
              <X className="h-5 w-5" />
            </button>

            <div className="flex h-16 items-center gap-3 border-b border-white/[0.06] px-4">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl border border-gold-400/40 bg-gold-500/15 text-gold-400">
                <Menu className="h-5 w-5" />
              </div>
              <div className="min-w-0">
                <p className="truncate text-sm font-bold tracking-tight text-slate-100">
                  {t("brand.title")}
                </p>
                <p className="truncate text-[11px] text-slate-400">{t("brand.subtitle")}</p>
              </div>
            </div>

            <nav className="flex-1 space-y-1 p-4 overflow-y-auto">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.to === "/"}
                    onClick={onClose}
                    className={({ isActive }) =>
                      `flex items-center justify-between rounded-xl px-3.5 py-2.5 text-xs font-medium transition ${
                        isActive
                          ? "border border-gold-400/35 bg-gold-500/12 text-gold-400"
                          : "border border-transparent text-slate-400 hover:bg-white/[0.04] hover:text-slate-200"
                      }`
                    }
                  >
                    <span className="flex items-center gap-3">
                      <Icon className="h-4 w-4 shrink-0" />
                      <span>{t(item.labelKey)}</span>
                    </span>
                  </NavLink>
                );
              })}
            </nav>

            {user && (
              <div className="p-4 border-t border-white/[0.06]">
                <button
                  type="button"
                  onClick={handleLogout}
                  data-testid="mobile-drawer-logout-btn"
                  className="inline-flex w-full items-center gap-2 rounded-xl border border-rose-500/25 bg-rose-500/10 px-3 py-1.5 text-xs font-medium text-rose-300 transition hover:bg-rose-500/20"
                >
                  <LogOut className="h-3.5 w-3.5" />
                  <span>{t("topbar.logout")}</span>
                </button>
              </div>
            )}
          </nav>
        </>
      )}
      </>
  );
}
