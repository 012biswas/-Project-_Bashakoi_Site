import { createBrowserRouter, Navigate } from "react-router-dom";

import { AuthLayout } from "@/app/layouts/AuthLayout";
import { DashboardLayout } from "@/app/layouts/DashboardLayout";
import { PublicLayout } from "@/app/layouts/PublicLayout";
import { EulaPage } from "@/features/auth/pages/EulaPage";
import { LoginPage } from "@/features/auth/pages/LoginPage";
import { SignupPage } from "@/features/auth/pages/SignupPage";
import { BrowsePage } from "@/features/browse/pages/BrowsePage";
import { ListingDetailPage } from "@/features/browse/pages/ListingDetailPage";
import { ChatThreadPage } from "@/features/chat/pages/ChatThreadPage";
import { InboxPage } from "@/features/chat/pages/InboxPage";
import { DashboardPage } from "@/features/dashboard/pages/DashboardPage";
import { ProfilePage } from "@/features/dashboard/pages/ProfilePage";
import { SettingsPage } from "@/features/dashboard/pages/SettingsPage";
import { HealthPage } from "@/features/landing/pages/HealthPage";
import { LandingPage } from "@/features/landing/pages/LandingPage";
import { EditListingPage } from "@/features/listings-manage/pages/EditListingPage";
import { ListingsPage } from "@/features/listings-manage/pages/ListingsPage";
import { NewListingPage } from "@/features/listings-manage/pages/NewListingPage";
import { RequireAuth } from "@/shared/auth/RequireAuth";
import { PlaceholderPage } from "@/shared/components/PlaceholderPage";

export const router = createBrowserRouter([
  {
    element: <PublicLayout />,
    children: [
      { path: "/", element: <LandingPage /> },
      { path: "/health", element: <HealthPage /> },
    ],
  },
  {
    element: <AuthLayout />,
    children: [
      { path: "/login", element: <LoginPage /> },
      { path: "/signup", element: <SignupPage /> },
      { path: "/eula", element: <EulaPage /> },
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
      { path: "profile", element: <ProfilePage /> },
      { path: "preferences", element: <PlaceholderPage titleKey="nav.preferences" /> },
      { path: "settings", element: <SettingsPage /> },
      { path: "listings", element: <ListingsPage /> },
      { path: "listings/new", element: <NewListingPage /> },
      { path: "listings/:id/edit", element: <EditListingPage /> },
      { path: "browse", element: <BrowsePage /> },
      { path: "browse/listings/:id", element: <ListingDetailPage /> },
      { path: "browse/hosts/:id", element: <PlaceholderPage titleKey="nav.hostDetail" /> },
      { path: "browse/tenants/:id", element: <PlaceholderPage titleKey="nav.tenantDetail" /> },
      { path: "compare", element: <PlaceholderPage titleKey="nav.compare" /> },
      { path: "favorites", element: <PlaceholderPage titleKey="nav.favorites" /> },
      { path: "saved-searches", element: <PlaceholderPage titleKey="nav.savedSearches" /> },
      { path: "inbox", element: <InboxPage /> },
      { path: "inbox/:conversationId", element: <ChatThreadPage /> },
      { path: "bookings", element: <PlaceholderPage titleKey="nav.bookings" /> },
      { path: "analytics", element: <PlaceholderPage titleKey="nav.analytics" /> },
      { path: "analytics/areas/:id", element: <PlaceholderPage titleKey="nav.areaDetail" /> },
      { path: "notifications", element: <PlaceholderPage titleKey="nav.notifications" /> },
      { path: "verification", element: <PlaceholderPage titleKey="nav.verification" /> },
      {
        path: "admin/*",
        element: (
          <RequireAuth cap="admin.*">
            <PlaceholderPage titleKey="nav.admin" />
          </RequireAuth>
        ),
      },
    ],
  },
]);
