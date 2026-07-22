import React from "react";
import { Icon, IconName } from "./Icon";
import { useTenantUsage } from "../hooks/useTenantQuery";
import { useAIUsageStats } from "../hooks/useAIQuery";

// Headroom, not consumption: a meter runs moss while there's room and turns
// vermilion as it closes on the limit, matching how tiers read elsewhere.
const meterColor = (used: number, limit: number) => {
  const pct = limit ? (used / limit) * 100 : 0;
  if (pct >= 90) return "#C8461C";
  if (pct >= 75) return "#EC5B29";
  return "#4C7A5B";
};

interface UsageMeterProps {
  label: string;
  icon: IconName;
  value: string;
  used: number;
  limit: number;
  footnote: string;
  delay?: number;
}

const UsageMeter: React.FC<UsageMeterProps> = ({
  label,
  icon,
  value,
  used,
  limit,
  footnote,
  delay = 0,
}) => {
  const pct = limit ? Math.min((used / limit) * 100, 100) : 0;
  const color = meterColor(used, limit);

  return (
    <div
      className="group animate-rise-in rounded-xl border border-line bg-card p-5 shadow-soft transition-all duration-300 hover:-translate-y-0.5 hover:shadow-card"
      style={{ animationDelay: `${delay}ms` }}
    >
      <div className="flex items-start justify-between">
        <span className="font-mono text-[11px] font-semibold uppercase tracking-widest text-haze">
          {label}
        </span>
        <span className="text-haze transition-colors group-hover:text-signal">
          <Icon name={icon} size={16} />
        </span>
      </div>

      <div className="mt-3 font-display text-4xl font-semibold tnum text-ink">
        {value}
      </div>

      <div
        className="mt-4 h-1.5 overflow-hidden rounded-full bg-brand-softer"
        role="progressbar"
        aria-valuenow={Math.round(pct)}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={label}
      >
        <div
          className="h-full rounded-full transition-all duration-700"
          style={{ width: `${pct}%`, background: color }}
        />
      </div>

      <p className="mt-2.5 font-mono text-[11px] uppercase tracking-wider tnum text-haze">
        {footnote}
      </p>
    </div>
  );
};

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
    return (
      <div className="flex items-center gap-3 py-6 text-haze">
        <span className="h-4 w-4 animate-spin rounded-full border-2 border-line border-t-signal" />
        <span className="font-mono text-xs uppercase tracking-widest">
          Loading usage…
        </span>
      </div>
    );
  }

  if (usageError || !usage) {
    return (
      <div className="flex flex-col items-center gap-2 py-10 text-center">
        <Icon name="alert" size={22} className="text-haze" />
        <p className="text-sm font-medium text-ink">Usage data didn't load</p>
        <p className="max-w-xs text-sm text-haze">
          Reload the page to try again.
        </p>
      </div>
    );
  }

  const aiPct = usage.ai_requests_limit
    ? usage.ai_requests_used / usage.ai_requests_limit
    : 0;

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className="font-display text-xl font-semibold text-ink">
            This month
          </h2>
          <p className="eyebrow mt-0.5">what the team has used</p>
        </div>
        <span className="rounded bg-moss/15 px-2 py-1 font-mono text-[11px] font-semibold uppercase tracking-widest text-moss">
          {usage.plan} plan
        </span>
      </div>

      <div className="grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-4">
        <UsageMeter
          label="AI requests"
          icon="ai"
          value={usage.ai_requests_used.toLocaleString()}
          used={usage.ai_requests_used}
          limit={usage.ai_requests_limit}
          footnote={`${usage.ai_requests_remaining.toLocaleString()} left of ${usage.ai_requests_limit.toLocaleString()}`}
          delay={0}
        />
        <UsageMeter
          label="Storage"
          icon="database"
          value={`${(usage.storage_used_mb / 1000).toFixed(1)} GB`}
          used={usage.storage_used_mb}
          limit={usage.storage_limit_mb}
          footnote={`of ${(usage.storage_limit_mb / 1000).toFixed(0)} GB`}
          delay={60}
        />
        <UsageMeter
          label="Team members"
          icon="team"
          value={usage.total_users.toLocaleString()}
          used={usage.total_users}
          limit={usage.max_users}
          footnote={`of ${usage.max_users.toLocaleString()} seats`}
          delay={120}
        />
        <UsageMeter
          label="Leads"
          icon="leads"
          value={usage.total_leads.toLocaleString()}
          used={usage.total_leads}
          limit={usage.max_leads}
          footnote={`of ${usage.max_leads.toLocaleString()} limit`}
          delay={180}
        />
      </div>

      {aiUsage?.usage_by_type?.length ? (
        <section className="rounded-xl border border-line bg-card p-6 shadow-soft">
          <h3 className="font-display text-lg font-semibold text-ink">
            AI usage by feature
          </h3>
          <p className="eyebrow mt-0.5">requests this period</p>
          <ul className="mt-4 divide-y divide-line">
            {aiUsage.usage_by_type.map((item: any, index: number) => (
              <li
                key={index}
                className="flex items-center justify-between py-2.5"
              >
                <span className="text-sm capitalize text-ink-soft">
                  {item.type.replace(/_/g, " ")}
                </span>
                <span className="font-mono text-sm font-semibold tnum text-ink">
                  {item.count}
                </span>
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      {aiPct > 0.8 && (
        <section className="relative overflow-hidden rounded-xl border border-signal/30 bg-signal/5 p-6">
          <span className="absolute inset-y-0 left-0 w-1 bg-signal" />
          <div className="flex items-start gap-3">
            <Icon name="bolt" size={18} className="mt-0.5 text-signal-deep" />
            <div>
              <h3 className="font-display text-lg font-semibold text-ink">
                You're close to the AI limit
              </h3>
              <p className="mt-1 max-w-xl text-sm text-ink-soft">
                {Math.round(aiPct * 100)}% of this month's AI requests are
                spent. Upgrade to keep enrichment and email drafting running.
              </p>
              <button className="mt-4 inline-flex items-center gap-2 rounded-lg bg-signal px-4 py-2.5 text-sm font-semibold text-white shadow-signal transition hover:bg-signal-deep">
                Upgrade plan
              </button>
            </div>
          </div>
        </section>
      )}
    </div>
  );
};
