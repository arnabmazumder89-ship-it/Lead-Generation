import React from "react";
import { Link } from "react-router-dom";
import { Sidebar } from "../components/Sidebar";
import { StatReadout } from "../components/StatReadout";
import { TierMeter, scoreToTier, TIER_INFO, Tier } from "../components/TierMeter";
import { Icon } from "../components/Icon";
import { useCurrentUser } from "../hooks/useAuthQuery";
import { useLeads } from "../hooks/useLeadsQuery";

export const DashboardPage: React.FC = () => {
  const { data: user } = useCurrentUser();
  const { data, isLoading } = useLeads();

  const leads = data?.leads || [];
  const total = data?.total || 0;

  const statusCounts = {
    NEW: leads.filter((l) => l.status === "NEW").length,
    QUALIFIED: leads.filter((l) => l.status === "QUALIFIED").length,
    CONVERTED: leads.filter((l) => l.status === "CONVERTED").length,
  };

  const tierCounts = leads.reduce(
    (acc, l) => {
      acc[scoreToTier(l.lead_score)] += 1;
      return acc;
    },
    { A: 0, B: 0, C: 0 } as Record<Tier, number>
  );
  const tierMax = Math.max(1, ...Object.values(tierCounts));

  return (
    <div className="flex min-h-screen bg-canvas">
      <Sidebar />
      <main className="max-w-full flex-1 overflow-x-hidden px-5 py-8 lg:px-10">
        {/* Header */}
        <header className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-[11px] uppercase tracking-widest text-haze">
              Dashboard
            </p>
            <h1 className="mt-2 font-display text-3xl font-semibold tracking-tight text-ink">
              Welcome back, {user?.name?.split(" ")[0] || "there"}.
            </h1>
          </div>
          <Link
            to="/leads"
            className="inline-flex items-center gap-2 rounded-lg bg-signal px-4 py-2.5 text-sm font-semibold text-white shadow-signal transition hover:bg-signal-deep"
          >
            <Icon name="target" size={16} />
            Work the pipeline
          </Link>
        </header>

        {isLoading ? (
          <div className="mt-16 flex flex-col items-center gap-3 text-haze">
            <span className="h-6 w-6 animate-spin rounded-full border-2 border-line border-t-signal" />
            <span className="font-mono text-xs uppercase tracking-widest">
              Loading metrics…
            </span>
          </div>
        ) : (
          <>
            {/* Readouts */}
            <section className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
              <StatReadout
                label="Total leads"
                value={total.toLocaleString()}
                icon="leads"
                hint="all sources"
                delay={0}
              />
              <StatReadout
                label="Hot · Tier A"
                value={tierCounts.A}
                icon="signal"
                accent="signal"
                delay={60}
              >
                <TierMeter tier="A" showLabel={false} />
              </StatReadout>
              <StatReadout
                label="Qualified"
                value={statusCounts.QUALIFIED}
                icon="target"
                accent="moss"
                hint="in pipeline"
                delay={120}
              />
              <StatReadout
                label="Converted"
                value={statusCounts.CONVERTED}
                icon="trend-up"
                hint="closed won"
                delay={180}
              />
            </section>

            <div className="mt-6 grid gap-6 lg:grid-cols-5">
              {/* Tier distribution */}
              <section className="lg:col-span-2 animate-rise-in rounded-xl border border-line bg-card p-6 shadow-soft">
                <div className="flex items-center justify-between">
                  <h2 className="font-display text-lg font-semibold text-ink">
                    Signal distribution
                  </h2>
                  <Icon name="analytics" size={18} className="text-haze" />
                </div>
                <p className="mt-1 font-mono text-[11px] uppercase tracking-wider text-haze">
                  leads by quality tier
                </p>

                <div className="mt-6 space-y-5">
                  {(["A", "B", "C"] as Tier[]).map((t) => {
                    const count = tierCounts[t];
                    const pct = Math.round((count / tierMax) * 100);
                    return (
                      <div key={t}>
                        <div className="mb-1.5 flex items-center justify-between">
                          <span className="flex items-center gap-2">
                            <TierMeter tier={t} showLabel={false} />
                            <span className="text-sm font-medium capitalize text-ink">
                              {TIER_INFO[t].label}
                            </span>
                            <span className="font-mono text-[11px] uppercase tracking-wider text-haze">
                              tier {t}
                            </span>
                          </span>
                          <span className="font-mono text-sm font-semibold tnum text-ink">
                            {count}
                          </span>
                        </div>
                        <div className="h-2 overflow-hidden rounded-full bg-brand-softer">
                          <div
                            className="h-full rounded-full transition-all duration-700"
                            style={{
                              width: `${pct}%`,
                              background: TIER_INFO[t].color,
                            }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </section>

              {/* Recent leads */}
              <section className="lg:col-span-3 animate-rise-in overflow-hidden rounded-xl border border-line bg-card shadow-soft">
                <div className="flex items-center justify-between border-b border-line px-6 py-4">
                  <h2 className="font-display text-lg font-semibold text-ink">
                    Recent leads
                  </h2>
                  <Link
                    to="/leads"
                    className="font-mono text-[11px] uppercase tracking-wider text-signal transition hover:text-signal-deep"
                  >
                    View all →
                  </Link>
                </div>

                {leads.length === 0 ? (
                  <div className="flex flex-col items-center gap-2 px-6 py-14 text-center">
                    <Icon name="leads" size={26} className="text-haze" />
                    <p className="text-sm font-medium text-ink">No leads yet</p>
                    <p className="max-w-xs text-sm text-haze">
                      Head to Leads and run Find New Leads to start filling the
                      pipeline.
                    </p>
                  </div>
                ) : (
                  <ul className="divide-y divide-line">
                    {leads.slice(0, 6).map((lead) => (
                      <li key={lead.id}>
                        <Link
                          to={`/leads/${lead.id}`}
                          className="flex items-center justify-between gap-4 px-6 py-3.5 transition hover:bg-brand-softer/40"
                        >
                          <div className="flex min-w-0 items-center gap-3">
                            <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-brand-softer font-display text-sm font-semibold text-moss">
                              {lead.name?.charAt(0)?.toUpperCase() || "?"}
                            </span>
                            <div className="min-w-0">
                              <p className="truncate text-sm font-semibold text-ink">
                                {lead.name}
                              </p>
                              <p className="truncate font-mono text-[11px] text-haze">
                                {lead.email}
                              </p>
                            </div>
                          </div>
                          <TierMeter score={lead.lead_score} />
                        </Link>
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            </div>
          </>
        )}
      </main>
    </div>
  );
};
