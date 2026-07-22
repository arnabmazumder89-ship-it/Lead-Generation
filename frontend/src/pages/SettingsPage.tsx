import React from "react";
import { Sidebar } from "../components/Sidebar";
import { TenantDashboard } from "../components/TenantDashboard";
import { ImportHistoryPanel } from "../components/ImportHistoryPanel";

export const SettingsPage: React.FC = () => {
  return (
    <div className="flex min-h-screen bg-canvas">
      <Sidebar />
      <main className="max-w-full flex-1 space-y-8 overflow-x-hidden px-5 py-8 lg:px-10">
        <header>
          <p className="eyebrow">Settings</p>
          <h1 className="mt-2 font-display text-3xl font-semibold tracking-tight text-ink">
            Plan and usage
          </h1>
          <p className="mt-1 max-w-2xl text-sm text-haze">
            Review your plan limits and see how the team is spending automation
            runs and AI credits.
          </p>
        </header>

        <section className="animate-rise-in rounded-xl border border-line bg-card p-6 shadow-soft lg:p-8">
          <TenantDashboard />
        </section>

        <ImportHistoryPanel />
      </main>
    </div>
  );
};
