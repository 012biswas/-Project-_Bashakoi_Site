import {
  Building2,
  LayoutDashboard,
  MessageSquare,
  Search,
  Settings,
  ShieldAlert,
  User,
  Users,
  type LucideIcon,
} from "lucide-react";

export type NavItem = {
  to: string;
  /** i18n key */
  label: string;
  icon: LucideIcon;
  cap?: string;
};

const dashboard = { to: "/app/dashboard", label: "nav.dashboard", icon: LayoutDashboard };
const browse = { to: "/app/browse", label: "nav.browse", icon: Search, cap: "listing.browse" };
const inbox = { to: "/app/inbox", label: "nav.inbox", icon: MessageSquare };
const profile = { to: "/app/profile", label: "nav.profile", icon: User };
const settings = { to: "/app/settings", label: "nav.settings", icon: Settings };

export const navByRole: Record<"tenant" | "host" | "admin", NavItem[]> = {
  tenant: [dashboard, browse, inbox, profile, settings],
  host: [
    dashboard,
    { to: "/app/listings", label: "nav.listings", icon: Building2, cap: "listing.create" },
    browse,
    inbox,
    profile,
    settings,
  ],
  admin: [
    { to: "/app/admin", label: "nav.overview", icon: LayoutDashboard, cap: "admin.*" },
    { to: "/app/admin/users", label: "nav.users", icon: Users, cap: "admin.*" },
    { to: "/app/admin/reports", label: "nav.reports", icon: ShieldAlert, cap: "admin.*" },
  ],
};
