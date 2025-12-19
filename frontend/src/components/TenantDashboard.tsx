import React from "react";
import { useTenantUsage } from "../hooks/useTenantQuery";
import { useAIUsageStats } from "../hooks/useAIQuery";

export const TenantDashboard: React.FC = () => {
  const {
    data: usage,
    isLoading: usageLoading,
    error: usageError,
  } = useTenantUsage();
  const { data: aiUsageResponse, isLoading: aiLoading } = useAIUsageStats();

  const aiUsage = aiUsageResponse?.data;
  const loading = usageLoading || aiLoading;

  if (loading) {
    return <div className="text-ink/60">Loading usage...</div>;
  }

  if (usageError || !usage) {
    return <div className="text-ink/60">No usage data available</div>;
  }

  const getUsageColor = (used: number, limit: number) => {
    const percentage = limit ? (used / limit) * 100 : 0;
    if (percentage >= 90) return "bg-red-400";
    if (percentage >= 75) return "bg-amber-400";
    return "bg-accent";
  };

  return (
    <div className="space-y-8">
      <div className="space-y-2">
        <h2 className="text-2xl font-semibold text-ink">Usage Dashboard</h2>
        <p className="text-ink/70">
          Plan: <span className="font-medium capitalize">{usage.plan}</span>
        </p>
      </div>

      {/* AI Usage */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white/80 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-ink/70 uppercase tracking-wide">
              AI Requests
            </h3>
            <span className="text-2xl">🤖</span>
          </div>
          <div className="text-3xl font-semibold text-ink mb-3">
            {usage.ai_requests_used.toLocaleString()}
          </div>
          <div className="flex items-center gap-2">
            <div className="flex-1 bg-brand-softer/60 rounded-full h-2">
              <div
                className={`h-2 rounded-full transition-all ${getUsageColor(
                  usage.ai_requests_used,
                  usage.ai_requests_limit
                )}`}
                style={{
                  width: `${Math.min(
                    (usage.ai_requests_used / usage.ai_requests_limit) * 100,
                    100
                  )}%`,
                }}
              />
            </div>
          </div>
          <p className="mt-3 text-sm text-ink/60">
            {usage.ai_requests_remaining.toLocaleString()} remaining of{" "}
            {usage.ai_requests_limit.toLocaleString()}
          </p>
        </div>

        {/* Storage */}
        <div className="bg-white/80 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-ink/70 uppercase tracking-wide">
              Storage
            </h3>
            <span className="text-2xl">💾</span>
          </div>
          <div className="text-3xl font-semibold text-ink mb-3">
            {(usage.storage_used_mb / 1000).toFixed(1)} GB
          </div>
          <div className="flex items-center gap-2">
            <div className="flex-1 bg-brand-softer/60 rounded-full h-2">
              <div
                className={`h-2 rounded-full transition-all ${getUsageColor(
                  usage.storage_used_mb,
                  usage.storage_limit_mb
                )}`}
                style={{
                  width: `${Math.min(
                    (usage.storage_used_mb / usage.storage_limit_mb) * 100,
                    100
                  )}%`,
                }}
              />
            </div>
          </div>
          <p className="mt-3 text-sm text-ink/60">
            of {(usage.storage_limit_mb / 1000).toFixed(0)} GB limit
          </p>
        </div>

        {/* Users */}
        <div className="bg-white/80 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-ink/70 uppercase tracking-wide">
              Team Members
            </h3>
            <span className="text-2xl">👥</span>
          </div>
          <div className="text-3xl font-semibold text-ink mb-3">
            {usage.total_users.toLocaleString()}
          </div>
          <div className="flex items-center gap-2">
            <div className="flex-1 bg-brand-softer/60 rounded-full h-2">
              <div
                className={`h-2 rounded-full transition-all ${getUsageColor(
                  usage.total_users,
                  usage.max_users
                )}`}
                style={{
                  width: `${Math.min(
                    (usage.total_users / usage.max_users) * 100,
                    100
                  )}%`,
                }}
              />
            </div>
          </div>
          <p className="mt-3 text-sm text-ink/60">
            of {usage.max_users.toLocaleString()} seats
          </p>
        </div>

        {/* Leads */}
        <div className="bg-white/80 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-ink/70 uppercase tracking-wide">
              Leads
            </h3>
            <span className="text-2xl">📊</span>
          </div>
          <div className="text-3xl font-semibold text-ink mb-3">
            {usage.total_leads.toLocaleString()}
          </div>
          <div className="flex items-center gap-2">
            <div className="flex-1 bg-brand-softer/60 rounded-full h-2">
              <div
                className={`h-2 rounded-full transition-all ${getUsageColor(
                  usage.total_leads,
                  usage.max_leads
                )}`}
                style={{
                  width: `${Math.min(
                    (usage.total_leads / usage.max_leads) * 100,
                    100
                  )}%`,
                }}
              />
            </div>
          </div>
          <p className="mt-3 text-sm text-ink/60">
            of {usage.max_leads.toLocaleString()} limit
          </p>
        </div>
      </div>

      {/* AI Usage by Type */}
      {aiUsage?.usage_by_type?.length ? (
        <div className="bg-white/85 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6">
          <h3 className="text-lg font-semibold text-ink mb-4">
            AI Usage by Feature
          </h3>
          <div className="space-y-3">
            {aiUsage.usage_by_type.map((item: any, index: number) => (
              <div
                key={index}
                className="flex items-center justify-between border-b border-brand/10 pb-3 last:border-none last:pb-0"
              >
                <span className="text-sm text-ink/70 capitalize">
                  {item.type.replace(/_/g, " ")}
                </span>
                <span className="text-sm font-medium text-ink">
                  {item.count} requests
                </span>
              </div>
            ))}
          </div>
        </div>
      ) : null}

      {/* Upgrade Prompt */}
      {usage.ai_requests_used / usage.ai_requests_limit > 0.8 && (
        <div className="bg-gradient-to-r from-brand-softer via-white to-surface border border-brand/20 rounded-2xl p-6 shadow-soft">
          <h3 className="text-lg font-semibold text-ink mb-2">
            ⚡ Running Low on AI Credits
          </h3>
          <p className="text-ink/70 mb-4">
            You've used{" "}
            {Math.round(
              (usage.ai_requests_used / usage.ai_requests_limit) * 100
            )}
            % of your monthly AI quota. Upgrade your plan for more.
          </p>
          <button className="px-6 py-2 rounded-xl bg-gradient-to-r from-accent to-brand text-white shadow-soft hover:shadow-card transition">
            Upgrade Plan
          </button>
        </div>
      )}
    </div>
  );
};
