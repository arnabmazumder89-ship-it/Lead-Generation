import React from "react";
import { Sidebar } from "../components/Sidebar";
import { useCurrentUser } from "../hooks/useAuthQuery";
import { useLeads } from "../hooks/useLeadsQuery";

export const DashboardPage: React.FC = () => {
  const { data: user } = useCurrentUser();
  const { data, isLoading } = useLeads();

  const leads = data?.leads || [];
  const total = data?.total || 0;

  const statusCounts = {
    NEW: leads.filter((l) => l.status === "NEW").length,
    CONTACTED: leads.filter((l) => l.status === "CONTACTED").length,
    QUALIFIED: leads.filter((l) => l.status === "QUALIFIED").length,
    CONVERTED: leads.filter((l) => l.status === "CONVERTED").length,
    LOST: leads.filter((l) => l.status === "LOST").length,
  };

  const statusStyles: Record<string, string> = {
    NEW: "bg-brand/15 text-accent",
    CONTACTED: "bg-accent/20 text-accent",
    QUALIFIED: "bg-brand-light/25 text-ink",
    CONVERTED: "bg-brand text-white",
    LOST: "bg-red-50 text-red-500",
  };

  return (
    <div className="flex min-h-screen bg-surface">
      <Sidebar />
      <div className="flex-1 p-4 lg:p-10 space-y-8 max-w-full overflow-x-hidden">
        <div className="flex flex-col gap-2">
          <h1 className="text-3xl font-semibold text-ink">Dashboard</h1>
          <p className="text-lg text-ink/70">
            Welcome back, <span className="font-medium">{user?.name}</span>.
            Here's a quick look at your growth.
          </p>
        </div>

        {isLoading ? (
          <div className="text-center py-16 text-ink/60">
            Loading metrics...
          </div>
        ) : (
          <>
            <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
              <div className="bg-white/70 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6">
                <h3 className="text-sm font-medium text-ink/60 mb-2">
                  Total Leads
                </h3>
                <p className="text-3xl font-semibold text-ink">{total}</p>
              </div>

              <div className="bg-white/70 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6">
                <h3 className="text-sm font-medium text-ink/60 mb-2">
                  New Leads
                </h3>
                <p className="text-3xl font-semibold text-accent">
                  {statusCounts.NEW}
                </p>
              </div>

              <div className="bg-white/70 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6">
                <h3 className="text-sm font-medium text-ink/60 mb-2">
                  Qualified
                </h3>
                <p className="text-3xl font-semibold text-ink">
                  {statusCounts.QUALIFIED}
                </p>
              </div>

              <div className="bg-white/70 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6">
                <h3 className="text-sm font-medium text-ink/60 mb-2">
                  Converted
                </h3>
                <p className="text-3xl font-semibold text-ink">
                  {statusCounts.CONVERTED}
                </p>
              </div>
            </div>

            <div className="bg-white/80 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-6">
              <h2 className="text-xl font-semibold text-ink mb-4">
                Recent Activity
              </h2>
              {leads.slice(0, 5).map((lead) => (
                <div
                  key={lead.id}
                  className="py-3 border-b border-brand/10 last:border-0"
                >
                  <div className="flex justify-between items-center">
                    <div>
                      <p className="font-medium text-ink">{lead.name}</p>
                      <p className="text-sm text-ink/60">{lead.email}</p>
                    </div>
                    <span
                      className={`px-3 py-1 rounded-full text-xs font-semibold tracking-wide ${
                        statusStyles[lead.status] || "bg-surface text-ink"
                      }`}
                    >
                      {lead.status}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </>
        )}
      </div>
    </div>
  );
};
