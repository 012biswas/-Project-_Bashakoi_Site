import { createBrowserRouter, Navigate } from "react-router-dom";

import { DashboardLayout } from "@/app/layouts/DashboardLayout";
import { PublicLayout } from "@/app/layouts/PublicLayout";
import { RequireAuth } from "@/shared/auth/RequireAuth";
import { LoginPage } from "@/features/auth/pages/LoginPage";
import { SignupPage } from "@/features/auth/pages/SignupPage";
import { BrowsePage } from "@/features/browse/pages/BrowsePage";
import { DashboardPage } from "@/features/dashboard/pages/DashboardPage";
import { HealthPage } from "@/features/landing/pages/HealthPage";
import { LandingPage } from "@/features/landing/pages/LandingPage";
import { PlaceholderPage } from "@/shared/components/PlaceholderPage";

export const router = createBrowserRouter([
  {
    element: <PublicLayout />,
    children: [
      { path: "/", element: <LandingPage /> },
      { path: "/health", element: <HealthPage /> },
      { path: "/login", element: <LoginPage /> },
      { path: "/signup", element: <SignupPage /> },
      { path: "/eula", element: <PlaceholderPage title="EULA (I1)" /> },
    ],
  },
  {
    path: "/app",
    element: (
      <RequireAuth>
        <DashboardLayout />
      </RequireAuth>
    ),
    children: [
      { index: true, element: <Navigate to="dashboard" replace /> },
      { path: "dashboard", element: <DashboardPage /> },
      { path: "profile", element: <PlaceholderPage title="Profile (I2)" /> },
      { path: "preferences", element: <PlaceholderPage title="Preferences (I2)" /> },
      { path: "settings", element: <PlaceholderPage title="Settings (I2)" /> },
      { path: "listings", element: <PlaceholderPage title="Listings (I3)" /> },
      { path: "listings/new", element: <PlaceholderPage title="New listing (I3)" /> },
      { path: "listings/:id/edit", element: <PlaceholderPage title="Edit listing (I3)" /> },
      { path: "browse", element: <BrowsePage /> },
      { path: "browse/listings/:id", element: <PlaceholderPage title="Listing detail (I4)" /> },
      { path: "browse/hosts/:id", element: <PlaceholderPage title="Host detail (I2)" /> },
      { path: "browse/tenants/:id", element: <PlaceholderPage title="Tenant detail (I4)" /> },
      { path: "compare", element: <PlaceholderPage title="Compare (I10)" /> },
      { path: "favorites", element: <PlaceholderPage title="Favorites (I4)" /> },
      { path: "saved-searches", element: <PlaceholderPage title="Saved searches (I4)" /> },
      { path: "inbox", element: <PlaceholderPage title="Inbox (I6)" /> },
      { path: "inbox/:conversationId", element: <PlaceholderPage title="Chat thread (I6)" /> },
      { path: "bookings", element: <PlaceholderPage title="Bookings (I7)" /> },
      { path: "analytics", element: <PlaceholderPage title="Analytics (I8)" /> },
      { path: "analytics/areas/:id", element: <PlaceholderPage title="Area detail (I8)" /> },
      { path: "notifications", element: <PlaceholderPage title="Notifications (I4)" /> },
      { path: "verification", element: <PlaceholderPage title="Verification (I11)" /> },
      { path: "admin/*", element: <PlaceholderPage title="Admin (I11)" /> },
    ],
  },
]);
