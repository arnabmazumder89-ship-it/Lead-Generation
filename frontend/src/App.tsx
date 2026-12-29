import React from "react";
import { BrowserRouter, Link, Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/AppShell";
import { ErrorNote } from "./components/ui";
import { useUser } from "./lib/api";
import { DiscoverPage } from "./pages/DiscoverPage";
import { LoginPage } from "./pages/LoginPage";
import { OpportunitiesPage } from "./pages/OpportunitiesPage";
import { OpportunityPage } from "./pages/OpportunityPage";
import { OutreachPage } from "./pages/OutreachPage";
import { OverviewPage } from "./pages/OverviewPage";
import { ProfilePage } from "./pages/ProfilePage";

/** Signed-in section. The shell mounts once, so it keeps its state across pages. */
const Protected: React.FC = () => {
  const { data, error, refetch } = useUser();
  if (error?.status === 401) return <Navigate to="/login" replace />;
  if (error && !data)
    return (
      <div className="mx-auto max-w-lg p-8">
        <ErrorNote error={error} retry={() => refetch()} />
      </div>
    );
  return data ? <AppShell /> : null;
};

const App: React.FC = () => (
  <BrowserRouter>
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route element={<Protected />}>
        <Route path="/" element={<OverviewPage />} />
        <Route path="/opportunities" element={<OpportunitiesPage />} />
        <Route path="/opportunities/:id" element={<OpportunityPage />} />
        <Route path="/discover" element={<DiscoverPage />} />
        <Route path="/outreach" element={<OutreachPage />} />
        <Route path="/profile" element={<ProfilePage />} />
        <Route
          path="*"
          element={
            <p className="text-ink-soft">
              There is no page here. <Link className="font-semibold text-signal underline" to="/">Go to the overview</Link>
            </p>
          }
        />
      </Route>
    </Routes>
  </BrowserRouter>
);

export default App;
