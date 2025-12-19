import React from "react";
import { Sidebar } from "../components/Sidebar";
import { TenantDashboard } from "../components/TenantDashboard";
import { ImportHistoryPanel } from "../components/ImportHistoryPanel";

export const SettingsPage: React.FC = () => {
  return (
    <div className="flex min-h-screen bg-surface">
      <Sidebar />
      <div className="flex-1 p-4 lg:p-10 space-y-8 max-w-full overflow-x-hidden">
        <div className="space-y-2">
          <h1 className="text-3xl font-semibold text-ink">Settings & Usage</h1>
          <p className="text-ink/70 max-w-2xl">
            Manage tenant preferences, review plan limits, and monitor how your
            team engages with automations and AI credits.
          </p>
        </div>

        <div className="bg-white/85 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-8">
          <TenantDashboard />
        </div>

        <ImportHistoryPanel />
      </div>
    </div>
  );
};
