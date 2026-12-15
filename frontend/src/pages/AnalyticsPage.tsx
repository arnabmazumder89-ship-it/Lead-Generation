import React from "react";
import { StatReadout } from "../components/StatReadout";
import { Icon } from "../components/Icon";
import {
  useAnalyticsOverview,
  useConversionBySource,
  useLeadScoreDistribution,
  useTimeToConversion,
} from "../hooks/useAnalyticsQuery";
import {
  Area,
  AreaChart,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  BarChart,
  Bar,
  LabelList,
} from "recharts";

// Validated chart hues (dataviz six-checks pass vs. #EC5B29, light mode):
//   green = volume / counts,  signal = conversion / outcome.
const VIZ_GREEN = "#1F9D6B";
const SIGNAL = "#EC5B29";
const GRID = "#EAE5DC";
// Axis labels are text, so they track the haze token (4.80:1 on canvas).
const AXIS = "#66726D";
const monoTick = { fill: AXIS, fontSize: 11, fontFamily: "JetBrains Mono" };

const STATUS_ORDER = [
  "NEW",
  "CONTACTED",
  "QUALIFIED",
  "DEMO_BOOKED",
  "PILOT",
  "CONVERTED",
  "LOST",
];
const prettyStatus = (s: string) =>
  s.charAt(0) + s.slice(1).toLowerCase().replace("_", " ");

// Shared tooltip — white card, hairline border, mono readout with a color chip.
const ChartTooltip: React.FC<any> = ({ active, payload, label, unit }) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-lg border border-line bg-card px-3 py-2 shadow-card">
      {label !== undefined && (
        <p className="mb-1 font-mono text-[10px] uppercase tracking-widest text-haze">
          {label}
        </p>
      )}
      {payload.map((p: any) => (
        <div key={p.dataKey} className="flex items-center gap-2">
          <span
            className="h-2.5 w-2.5 rounded-sm"
            style={{ background: p.color || p.fill }}
          />
          <span className="text-sm font-medium text-ink">
            {p.name}:{" "}
            <span className="font-mono font-semibold tnum">
              {p.value}
              {unit || ""}
            </span>
          </span>
        </div>
      ))}
    </div>
  );
};

/**
 * A chart panel that owns its own loading, error and empty states.
 *
 * Each panel is fed by its own query, so one endpoint being down costs you
 * that panel and nothing else.
 */
const ChartFrame: React.FC<{
  title: string;
  hint?: string;
  children: React.ReactNode;
  className?: string;
  isLoading?: boolean;
  isError?: boolean;
  isEmpty?: boolean;
  emptyMessage?: string;
  onRetry?: () => void;
}> = ({
  title,
  hint,
  children,
  className = "",
  isLoading,
  isError,
  isEmpty,
  emptyMessage = "No data for this period yet.",
  onRetry,
}) => (
  <section
    className={`animate-rise-in rounded-xl border border-line bg-card p-6 shadow-soft ${className}`}
  >
    <div className="mb-5">
      <h2 className="font-display text-lg font-semibold tracking-tight text-ink">
        {title}
      </h2>
      {hint && <p className="eyebrow mt-0.5">{hint}</p>}
    </div>

    {isLoading ? (
      <div className="flex h-[280px] flex-col items-center justify-center gap-3 text-haze">
        <span className="h-5 w-5 animate-spin rounded-full border-2 border-line border-t-signal" />
        <span className="font-mono text-[11px] uppercase tracking-widest">
          Loading
        </span>
      </div>
    ) : isError ? (
      <div className="flex h-[280px] flex-col items-center justify-center gap-3 text-center">
        <Icon name="alert" size={22} className="text-signal-deep" />
        <p className="text-sm text-ink-soft">This chart didn't load.</p>
        {onRetry && (
          <button
            onClick={onRetry}
            className="inline-flex items-center gap-1.5 rounded-lg border border-line px-3 py-1.5 font-mono text-[11px] uppercase tracking-wider text-ink-soft transition hover:border-signal/40 hover:text-signal-deep"
          >
            <Icon name="refresh" size={13} />
            Retry
          </button>
        )}
      </div>
    ) : isEmpty ? (
      <div className="flex h-[280px] items-center justify-center">
        <p className="text-sm text-haze">{emptyMessage}</p>
      </div>
    ) : (
      children
    )}
  </section>
);

export const AnalyticsPage: React.FC = () => {
  const overview = useAnalyticsOverview();
  const bySource = useConversionBySource();
  const distribution = useLeadScoreDistribution();
  const timing = useTimeToConversion();

  const analytics = overview.data;
  // lead_counts is typed as required, but nothing validates the response at
  // runtime, and reading it unguarded threw the whole page away.
  const leadCounts = analytics?.lead_counts ?? {};
  const totalLeads = Object.values(leadCounts).reduce((a, b) => a + b, 0);
  const statusData = STATUS_ORDER.filter(
    (s) => leadCounts[s] !== undefined
  ).map((s) => ({ status: prettyStatus(s), count: leadCounts[s] }));

  const conversionBySource = bySource.data ?? [];
  const scoreDistribution = distribution.data ?? [];
  const timeToConversion = timing.data;

  // An em dash reads as "not available" without implying a value of zero.
  const readout = <T,>(ready: boolean, value: () => T) =>
    ready ? value() : "—";

  const anyLoading =
    overview.isFetching ||
    bySource.isFetching ||
    distribution.isFetching ||
    timing.isFetching;

  const refreshAll = () => {
    void overview.refetch();
    void bySource.refetch();
    void distribution.refetch();
    void timing.refetch();
  };

  return (
    <>
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="eyebrow">Analytics</p>
          <h1 className="mt-2 font-display text-3xl font-semibold tracking-tight text-ink">
            Performance
          </h1>
          <p className="mt-2 max-w-xl text-sm text-ink-soft">
            Where leads convert, where they stall, and how quickly they close.
          </p>
        </div>
        <button
          onClick={refreshAll}
          disabled={anyLoading}
          className="inline-flex items-center gap-2 rounded-lg border border-line px-4 py-2 font-mono text-[11px] uppercase tracking-wider text-ink-soft transition hover:border-signal/40 hover:text-signal-deep disabled:opacity-50"
        >
          <Icon
            name="refresh"
            size={14}
            className={anyLoading ? "animate-spin" : ""}
          />
          {anyLoading ? "Refreshing" : "Refresh"}
        </button>
      </header>

      {/* A failure in one endpoint costs its own readouts, not the page. */}
      {overview.isError && timing.isError && (
        <div
          role="alert"
          className="mt-6 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-signal/25 bg-signal/[0.06] px-4 py-3 text-sm text-signal-deep"
        >
          <span className="flex items-center gap-2">
            <Icon name="alert" size={15} className="shrink-0" />
            Analytics didn't load. The API may be unreachable.
          </span>
          <button
            onClick={refreshAll}
            className="font-mono text-[11px] uppercase tracking-wider underline"
          >
            Try again
          </button>
        </div>
      )}

      {/* KPIs */}
      <section className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        <StatReadout
          label="Conversion rate"
          value={readout(!!analytics, () => `${analytics!.conversion_rate}%`)}
          icon="trend-up"
          accent="signal"
          delay={0}
        />
        <StatReadout
          label="Total leads"
          value={readout(!!analytics, () => totalLeads.toLocaleString())}
          icon="leads"
          hint="all sources"
          delay={60}
        />
        <StatReadout
          label="Avg. time to convert"
          value={readout(!!timeToConversion, () => (
            <>
              {timeToConversion!.average_days}
              <span className="ml-1 font-sans text-base text-haze">days</span>
            </>
          ))}
          icon="target"
          delay={120}
        />
        <StatReadout
          label="Total conversions"
          value={readout(
            !!timeToConversion,
            () => timeToConversion!.total_conversions
          )}
          icon="signal"
          accent="moss"
          hint="closed won"
          delay={180}
        />
      </section>

      {/* Conversion by source */}
      <ChartFrame
        title="Conversion rate by source"
        hint="which channels actually close"
        className="mt-6"
        isLoading={bySource.isLoading}
        isError={bySource.isError}
        isEmpty={conversionBySource.length === 0}
        emptyMessage="No conversions recorded by source yet."
        onRetry={() => void bySource.refetch()}
      >
          <ResponsiveContainer width="100%" height={300}>
            <BarChart
              data={conversionBySource}
              margin={{ top: 8, right: 8, bottom: 8, left: 0 }}
            >
              <CartesianGrid vertical={false} stroke={GRID} />
              <XAxis
                dataKey="source"
                angle={-30}
                textAnchor="end"
                height={70}
                tick={monoTick}
                tickLine={false}
                axisLine={{ stroke: GRID }}
              />
              <YAxis
                unit="%"
                tick={monoTick}
                tickLine={false}
                axisLine={false}
                width={44}
              />
              <Tooltip
                content={<ChartTooltip unit="%" />}
                cursor={{ fill: "rgba(236,91,41,0.06)" }}
              />
              <Bar
                dataKey="conversion_rate"
                name="Conversion"
                fill={SIGNAL}
                radius={[4, 4, 0, 0]}
                maxBarSize={46}
              />
            </BarChart>
          </ResponsiveContainer>

          <div className="mt-6 overflow-x-auto">
            <table className="min-w-full">
              <thead>
                <tr className="border-b border-line">
                  {["Source", "Total", "Converted", "Rate"].map((h, i) => (
                    <th
                      key={h}
                      className={`px-4 py-2.5 font-mono text-[10px] font-semibold uppercase tracking-widest text-haze ${
                        i === 0 ? "text-left" : "text-right"
                      }`}
                    >
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {conversionBySource.map((item) => (
                  <tr key={item.source} className="hover:bg-brand-softer/40">
                    <td className="px-4 py-3 text-sm font-medium capitalize text-ink">
                      {item.source.replace("_", " ")}
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-sm tnum text-ink-soft">
                      {item.total_leads}
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-sm tnum text-ink-soft">
                      {item.converted}
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-sm font-semibold tnum text-signal-deep">
                      {item.conversion_rate}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
      </ChartFrame>

      {/* Score distribution — split into two single-axis charts */}
      <div className="mt-6 grid gap-6 lg:grid-cols-2">
          <ChartFrame
            title="Leads by score range"
            hint="volume"
            isLoading={distribution.isLoading}
            isError={distribution.isError}
            isEmpty={scoreDistribution.length === 0}
            onRetry={() => void distribution.refetch()}
          >
            <ResponsiveContainer width="100%" height={280}>
              <BarChart
                data={scoreDistribution}
                margin={{ top: 8, right: 8, bottom: 8, left: 0 }}
              >
                <CartesianGrid vertical={false} stroke={GRID} />
                <XAxis
                  dataKey="score_range"
                  tick={monoTick}
                  tickLine={false}
                  axisLine={{ stroke: GRID }}
                />
                <YAxis
                  tick={monoTick}
                  tickLine={false}
                  axisLine={false}
                  width={36}
                />
                <Tooltip
                  content={<ChartTooltip />}
                  cursor={{ fill: "rgba(31,157,107,0.07)" }}
                />
                <Bar
                  dataKey="count"
                  name="Leads"
                  fill={VIZ_GREEN}
                  radius={[4, 4, 0, 0]}
                  maxBarSize={54}
                />
              </BarChart>
            </ResponsiveContainer>
          </ChartFrame>

          <ChartFrame
            title="Conversion by score range"
            hint="outcome"
            isLoading={distribution.isLoading}
            isError={distribution.isError}
            isEmpty={scoreDistribution.length === 0}
            onRetry={() => void distribution.refetch()}
          >
            <ResponsiveContainer width="100%" height={280}>
              <BarChart
                data={scoreDistribution}
                margin={{ top: 8, right: 8, bottom: 8, left: 0 }}
              >
                <CartesianGrid vertical={false} stroke={GRID} />
                <XAxis
                  dataKey="score_range"
                  tick={monoTick}
                  tickLine={false}
                  axisLine={{ stroke: GRID }}
                />
                <YAxis
                  unit="%"
                  tick={monoTick}
                  tickLine={false}
                  axisLine={false}
                  width={44}
                />
                <Tooltip
                  content={<ChartTooltip unit="%" />}
                  cursor={{ fill: "rgba(236,91,41,0.06)" }}
                />
                <Bar
                  dataKey="conversion_rate"
                  name="Conversion"
                  fill={SIGNAL}
                  radius={[4, 4, 0, 0]}
                  maxBarSize={54}
                />
              </BarChart>
            </ResponsiveContainer>
          </ChartFrame>
      </div>

      {/* Time series + status */}
      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <ChartFrame
          title="Leads over time"
          hint="new leads per day"
          isLoading={overview.isLoading}
          isError={overview.isError}
          isEmpty={!analytics?.time_series?.length}
          onRetry={() => void overview.refetch()}
        >
          <ResponsiveContainer width="100%" height={300}>
            <AreaChart
              data={analytics?.time_series ?? []}
              margin={{ top: 8, right: 8, bottom: 8, left: 0 }}
            >
              <defs>
                <linearGradient id="areaFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor={VIZ_GREEN} stopOpacity={0.22} />
                  <stop offset="100%" stopColor={VIZ_GREEN} stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid vertical={false} stroke={GRID} />
              <XAxis
                dataKey="date"
                tick={monoTick}
                tickLine={false}
                axisLine={{ stroke: GRID }}
                minTickGap={24}
              />
              <YAxis
                tick={monoTick}
                tickLine={false}
                axisLine={false}
                width={36}
              />
              <Tooltip
                content={<ChartTooltip />}
                cursor={{ stroke: VIZ_GREEN, strokeWidth: 1 }}
              />
              <Area
                type="monotone"
                dataKey="count"
                name="Leads"
                stroke={VIZ_GREEN}
                strokeWidth={2}
                fill="url(#areaFill)"
                dot={false}
                activeDot={{ r: 4, fill: VIZ_GREEN }}
              />
            </AreaChart>
          </ResponsiveContainer>
        </ChartFrame>

        <ChartFrame
          title="Leads by status"
          hint="pipeline stage"
          isLoading={overview.isLoading}
          isError={overview.isError}
          isEmpty={statusData.length === 0}
          onRetry={() => void overview.refetch()}
        >
          <ResponsiveContainer width="100%" height={300}>
            <BarChart
              data={statusData}
              layout="vertical"
              margin={{ top: 4, right: 28, bottom: 4, left: 8 }}
            >
              <CartesianGrid horizontal={false} stroke={GRID} />
              <XAxis type="number" hide />
              <YAxis
                type="category"
                dataKey="status"
                tick={monoTick}
                tickLine={false}
                axisLine={false}
                width={92}
              />
              <Tooltip
                content={<ChartTooltip />}
                cursor={{ fill: "rgba(31,157,107,0.07)" }}
              />
              <Bar
                dataKey="count"
                name="Leads"
                fill={VIZ_GREEN}
                radius={[0, 4, 4, 0]}
                maxBarSize={22}
              >
                <LabelList
                  dataKey="count"
                  position="right"
                  className="fill-ink"
                  style={{
                    fontFamily: "JetBrains Mono",
                    fontSize: 11,
                    fontWeight: 600,
                  }}
                />
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </ChartFrame>
      </div>
    </>
  );
};
