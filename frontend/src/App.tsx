import React from "react";
import { BrowserRouter, Routes, Route, Navigate, Link } from "react-router-dom";
import { LandingPage } from "./pages/LandingPage";
import { LoginPage } from "./pages/LoginPage";
import { DashboardPage } from "./pages/DashboardPage";
import { LeadsPage } from "./pages/LeadsPage";
import { LeadDetailPage } from "./pages/LeadDetailPage";
import { AnalyticsPage } from "./pages/AnalyticsPage";
import { SettingsPage } from "./pages/SettingsPage";
import { AIToolsPage } from "./pages/AIToolsPage";
import { ColdEmailCampaignPage } from "./pages/ColdEmailCampaignPage";
import { TeamPage } from "./pages/TeamPage";
import { ScraperPage } from "./pages/ScraperPage";
import { SalesFollowupsLanding } from "./pages/SalesFollowupsLanding";
import { CrmCleanupLanding } from "./pages/CrmCleanupLanding";
import { DemoPage } from "./pages/DemoPage";
import { AppShell } from "./components/AppShell";
import { useCurrentUser } from "./hooks/useAuthQuery";
import { authService } from "./services/authService";

/**
 * Auth gate for the signed-in section. Renders the shell once for all of its
 * children, so the sidebar keeps its collapsed state across navigation.
 */
const ProtectedLayout: React.FC = () => {
  const { isLoading } = useCurrentUser();

  if (isLoading) {
    return (
      <div className="flex h-viewport flex-col items-center justify-center gap-3 bg-canvas text-ink-soft">
        <span className="h-6 w-6 animate-spin rounded-full border-2 border-line border-t-signal" />
        <span className="font-mono text-xs uppercase tracking-widest">
          Loading…
        </span>
      </div>
    );
  }

  if (!authService.isAuthenticated()) {
    return <Navigate to="/login" replace />;
  }

  return <AppShell />;
};

const NotFound: React.FC = () => (
  <div className="flex min-h-screen flex-col items-center justify-center gap-3 bg-canvas px-6 text-center">
    <p className="eyebrow">404</p>
    <h1 className="font-display text-3xl font-semibold tracking-tight text-ink">
      No page here
    </h1>
    <p className="max-w-sm text-sm text-ink-soft">
      The link may be out of date, or the page may have moved.
    </p>
    <Link
      to="/dashboard"
      className="mt-2 inline-flex items-center gap-2 rounded-lg bg-signal px-5 py-2.5 text-sm font-semibold text-white shadow-signal transition hover:bg-signal-deep"
    >
      Back to dashboard
    </Link>
  </div>
);

const App: React.FC = () => {
  return (
    <BrowserRouter>
      <div className="min-h-screen max-w-full overflow-x-hidden">
        <Routes>
          {/* Public */}
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route
            path="/landing/sales-followups"
            element={<SalesFollowupsLanding />}
          />
          <Route path="/landing/crm-cleanup" element={<CrmCleanupLanding />} />
          <Route path="/demo" element={<DemoPage />} />

          {/* Signed in — one shell for the whole section */}
          <Route element={<ProtectedLayout />}>
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/leads" element={<LeadsPage />} />
            <Route path="/leads/:id" element={<LeadDetailPage />} />
            <Route path="/analytics" element={<AnalyticsPage />} />
            <Route path="/ai-tools" element={<AIToolsPage />} />
            <Route path="/campaigns" element={<ColdEmailCampaignPage />} />
            <Route path="/team" element={<TeamPage />} />
            <Route path="/scrapers" element={<ScraperPage />} />
            <Route path="/settings" element={<SettingsPage />} />
          </Route>

          <Route path="*" element={<NotFound />} />
        </Routes>
      </div>
    </BrowserRouter>
  );
};

export default App;
