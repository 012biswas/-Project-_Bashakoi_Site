export type NavItem = {
  to: string;
  label: string;
  cap?: string;
};

export const navByRole: Record<"tenant" | "host" | "admin", NavItem[]> = {
  tenant: [
    { to: "/app/dashboard", label: "Dashboard" },
    { to: "/app/browse", label: "Browse", cap: "listing.browse" },
    { to: "/app/favorites", label: "Favorites" },
    { to: "/app/inbox", label: "Inbox" },
    { to: "/app/bookings", label: "Bookings" },
    { to: "/app/analytics", label: "Analytics" },
    { to: "/app/settings", label: "Settings" },
  ],
  host: [
    { to: "/app/dashboard", label: "Dashboard" },
    { to: "/app/listings", label: "Listings", cap: "listing.create" },
    { to: "/app/browse", label: "Browse", cap: "listing.browse" },
    { to: "/app/inbox", label: "Inbox" },
    { to: "/app/bookings", label: "Bookings" },
    { to: "/app/settings", label: "Settings" },
  ],
  admin: [
    { to: "/app/admin", label: "Overview", cap: "admin.*" },
    { to: "/app/admin/users", label: "Users", cap: "admin.*" },
    { to: "/app/admin/reports", label: "Reports", cap: "admin.*" },
  ],
};
