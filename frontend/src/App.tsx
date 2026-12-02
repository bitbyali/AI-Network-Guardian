import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Navigate, Outlet, Route, Routes } from "react-router-dom";

import { AppShell } from "./components/layout/AppShell";
import { AuthProvider, useAuth } from "./hooks/useAuth";
import { LiveTelemetryProvider } from "./hooks/useLiveTelemetry";
import { LoginPage } from "./pages/LoginPage";
import { NetworkAnalyticsPage } from "./pages/NetworkAnalyticsPage";
import { OverviewPage } from "./pages/OverviewPage";
import { Phase2ModulePlaceholder } from "./pages/Phase2ModulePlaceholder";
import { ServerDetailsPage } from "./pages/ServerDetailsPage";
import { ServersPage } from "./pages/ServersPage";
import { SettingsPage } from "./pages/SettingsPage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

function ProtectedDashboardLayout() {
  const { user, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-obsidian-950 text-xs text-slate-400">
        Initializing secure session...
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  return (
    <LiveTelemetryProvider enabled={Boolean(user)}>
      <AppShell>
        <Outlet />
      </AppShell>
    </LiveTelemetryProvider>
  );
}

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route element={<ProtectedDashboardLayout />}>
              <Route path="/" element={<OverviewPage />} />
              <Route path="/servers" element={<ServersPage />} />
              <Route path="/servers/:serverId" element={<ServerDetailsPage />} />
              <Route path="/network" element={<NetworkAnalyticsPage />} />
              <Route
                path="/anomalies"
                element={<Phase2ModulePlaceholder titleKey="nav.anomalies" />}
              />
              <Route
                path="/predictions"
                element={<Phase2ModulePlaceholder titleKey="nav.predictions" />}
              />
              <Route
                path="/alerts"
                element={<Phase2ModulePlaceholder titleKey="nav.alerts" />}
              />
              <Route
                path="/assistant"
                element={<Phase2ModulePlaceholder titleKey="nav.assistant" />}
              />
              <Route
                path="/reports"
                element={<Phase2ModulePlaceholder titleKey="nav.reports" />}
              />
              <Route path="/settings" element={<SettingsPage />} />
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}
