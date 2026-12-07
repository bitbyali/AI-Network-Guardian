import {
  FileText,
  LayoutDashboard,
  Server,
  Settings,
} from "lucide-react";

export interface NavItem {
  to: string;
  labelKey: string;
  icon: typeof LayoutDashboard;
}

export const NAV_ITEMS: NavItem[] = [
  { to: "/", labelKey: "nav.overview", icon: LayoutDashboard },
  { to: "/servers", labelKey: "nav.servers", icon: Server },
  { to: "/reports", labelKey: "nav.reports", icon: FileText },
  { to: "/settings", labelKey: "nav.settings", icon: Settings },
];
