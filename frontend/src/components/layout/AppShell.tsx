import { Shield } from "lucide-react";
import { useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { NavLink } from "react-router-dom";

import { MobileDrawer } from "./MobileDrawer";
import { NAV_ITEMS } from "./navItems";
import { TopBar } from "./TopBar";

export function AppShell({ children }: { children: ReactNode }) {
  const { t } = useTranslation();
  const [drawerOpen, setDrawerOpen] = useState(false);

  const toggleDrawer = () => setDrawerOpen((isOpen) => !isOpen);
  const closeDrawer = () => setDrawerOpen(false);

  return (
    <div className="flex min-h-screen bg-obsidian-950 text-slate-100">
      {/* Desktop-only persistent sidebar (unchanged layout). Hidden on mobile; the drawer covers mobile instead. */}
      <aside
        data-testid="app-sidebar"
        className="hidden w-64 shrink-0 flex-col border-e border-white/[0.07] bg-obsidian-900/95 lg:flex"
      >
        <div className="flex h-16 items-center gap-3 border-b border-white/[0.06] px-5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl border border-gold-400/40 bg-gold-500/15 text-gold-400">
            <Shield className="h-5 w-5" />
          </div>
          <div className="min-w-0">
            <p className="truncate text-sm font-bold tracking-tight text-slate-100">
              {t("brand.title")}
            </p>
            <p className="truncate text-[11px] text-slate-400">{t("brand.subtitle")}</p>
          </div>
        </div>

        <nav className="flex-1 space-y-1 p-3">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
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
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <TopBar menuToggle={toggleDrawer} menuIsOpen={drawerOpen} />
        <main className="flex-1 p-6">{children}</main>
      </div>

      {/* Mobile drawer (rtl/ltr aware). Replaces the hidden sidebar on mobile viewports. */}
      <MobileDrawer isOpen={drawerOpen} onClose={closeDrawer} />
    </div>
  );
}
