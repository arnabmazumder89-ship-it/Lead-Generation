import React, { useState, useEffect } from "react";
import { Sidebar } from "../components/Sidebar";
import { analyticsService } from "../services/analyticsService";
import { AnalyticsOverview } from "../types/Analytics";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar,
} from "recharts";

const COLORS = [
  "#96A78D",
  "#B6CEB4",
  "#709B88",
  "#D9E9CF",
  "#2F3C2C",
  "#8FB9A2",
  "#E2E8DD",
];

const tooltipStyle = {
  borderRadius: 12,
  borderColor: "#D9E9CF",
  backgroundColor: "#ffffff",
};

interface ConversionBySource {
  source: string;
  total_leads: number;
  converted: number;
  conversion_rate: number;
}

interface LeadScoreDistribution {
  score_range: string;
  count: number;
  converted: number;
  conversion_rate: number;
}

interface TimeToConversion {
  average_days: number;
  median_days: number;
  total_conversions: number;
}

export const AnalyticsPage: React.FC = () => {
  const [analytics, setAnalytics] = useState<AnalyticsOverview | null>(null);
  const [conversionBySource, setConversionBySource] = useState<
    ConversionBySource[]
  >([]);
  const [scoreDistribution, setScoreDistribution] = useState<
    LeadScoreDistribution[]
  >([]);
  const [timeToConversion, setTimeToConversion] =
    useState<TimeToConversion | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    void loadAnalytics();
  }, []);

  const loadAnalytics = async () => {
    try {
      const [overview, bySource, distribution, timeData] = await Promise.all([
        analyticsService.getOverview(),
        analyticsService.getConversionBySource(),
        analyticsService.getLeadScoreDistribution(),
        analyticsService.getTimeToConversion(),
      ]);

      setAnalytics(overview);
      setConversionBySource(bySource);
      setScoreDistribution(distribution);
      setTimeToConversion(timeData);
    } catch (error) {
      // Error will be shown via UI state
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex min-h-screen bg-surface">
        <Sidebar />
        <div className="flex-1 p-10 flex items-center justify-center">
          <div className="text-xl text-ink/60">Loading analytics...</div>
        </div>
      </div>
    );
  }

  if (!analytics) {
    return (
      <div className="flex min-h-screen bg-surface">
        <Sidebar />
        <div className="flex-1 p-10 flex items-center justify-center">
          <div className="bg-red-50 border border-red-200 text-red-700 px-6 py-4 rounded-xl shadow-sm">
            Failed to load analytics
          </div>
        </div>
      </div>
    );
  }

  const pieData = Object.entries(analytics.lead_counts).map(
    ([name, value]) => ({
      name,
      value,
    })
  );

  return (
    <div className="flex min-h-screen bg-surface">
      <Sidebar />
      <div className="flex-1 p-4 lg:p-10 space-y-8 max-w-full overflow-x-hidden">
        <div className="space-y-2">
          <h1 className="text-3xl font-semibold text-ink">
            Analytics Dashboard
          </h1>
          <p className="text-ink/70">
            Track performance, identify conversion bottlenecks, and celebrate
            wins with a clear visual summary.
          </p>
        </div>

        <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
          <div className="bg-white/85 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6">
            <h3 className="text-sm font-medium text-ink/60 uppercase tracking-wide">
              Conversion Rate
            </h3>
            <p className="text-4xl font-semibold text-accent mt-2">
              {analytics.conversion_rate}%
            </p>
          </div>

          <div className="bg-white/85 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6">
            <h3 className="text-sm font-medium text-ink/60 uppercase tracking-wide">
              Total Leads
            </h3>
            <p className="text-4xl font-semibold text-ink mt-2">
              {Object.values(analytics.lead_counts).reduce((a, b) => a + b, 0)}
            </p>
          </div>

          {timeToConversion && (
            <>
              <div className="bg-white/85 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6">
                <h3 className="text-sm font-medium text-ink/60 uppercase tracking-wide">
                  Avg. Time to Convert
                </h3>
                <p className="text-4xl font-semibold text-ink mt-2">
                  {timeToConversion.average_days}
                  <span className="text-base text-ink/60 ml-1">days</span>
                </p>
              </div>

              <div className="bg-white/85 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6">
                <h3 className="text-sm font-medium text-ink/60 uppercase tracking-wide">
                  Total Conversions
                </h3>
                <p className="text-4xl font-semibold text-accent mt-2">
                  {timeToConversion.total_conversions}
                </p>
              </div>
            </>
          )}
        </div>

        {conversionBySource.length > 0 && (
          <div className="bg-white/90 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-6 space-y-6">
            <h2 className="text-xl font-semibold text-ink">
              Conversion Rate by Source
            </h2>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={conversionBySource}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E1E9DE" />
                <XAxis
                  dataKey="source"
                  angle={-35}
                  textAnchor="end"
                  height={80}
                  tick={{ fill: "#4B5C48" }}
                />
                <YAxis
                  label={{
                    value: "Conversion Rate %",
                    angle: -90,
                    position: "insideLeft",
                    fill: "#4B5C48",
                  }}
                  tick={{ fill: "#4B5C48" }}
                />
                <Tooltip
                  contentStyle={tooltipStyle}
                  cursor={{ fill: "rgba(150, 167, 141, 0.1)" }}
                />
                <Legend />
                <Bar
                  dataKey="conversion_rate"
                  fill="#96A78D"
                  name="Conversion Rate %"
                  radius={[12, 12, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>

            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-brand/15">
                <thead className="bg-brand-softer/60">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-semibold text-ink/70 uppercase tracking-wide">
                      Source
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-semibold text-ink/70 uppercase tracking-wide">
                      Total Leads
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-semibold text-ink/70 uppercase tracking-wide">
                      Converted
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-semibold text-ink/70 uppercase tracking-wide">
                      Conversion Rate
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white/80 divide-y divide-brand/10">
                  {conversionBySource.map((item) => (
                    <tr
                      key={item.source}
                      className="hover:bg-brand-softer/40 transition-colors"
                    >
                      <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-ink">
                        {item.source}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-ink/70">
                        {item.total_leads}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-ink/70">
                        {item.converted}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm font-semibold text-accent">
                        {item.conversion_rate}%
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {scoreDistribution.length > 0 && (
          <div className="bg-white/90 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-6">
            <h2 className="text-xl font-semibold text-ink mb-6">
              Lead Score Distribution & Conversion
            </h2>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={scoreDistribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E1E9DE" />
                <XAxis dataKey="score_range" tick={{ fill: "#4B5C48" }} />
                <YAxis
                  yAxisId="left"
                  label={{
                    value: "Lead Count",
                    angle: -90,
                    position: "insideLeft",
                    fill: "#4B5C48",
                  }}
                  tick={{ fill: "#4B5C48" }}
                />
                <YAxis
                  yAxisId="right"
                  orientation="right"
                  label={{
                    value: "Conversion %",
                    angle: 90,
                    position: "insideRight",
                    fill: "#4B5C48",
                  }}
                  tick={{ fill: "#4B5C48" }}
                />
                <Tooltip
                  contentStyle={tooltipStyle}
                  cursor={{ fill: "rgba(150, 167, 141, 0.1)" }}
                />
                <Legend />
                <Bar
                  yAxisId="left"
                  dataKey="count"
                  fill="#709B88"
                  name="Total Leads"
                  radius={[12, 12, 0, 0]}
                />
                <Bar
                  yAxisId="right"
                  dataKey="conversion_rate"
                  fill="#96A78D"
                  name="Conversion Rate %"
                  radius={[12, 12, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}

        <div className="grid md:grid-cols-2 gap-6">
          <div className="bg-white/90 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-6">
            <h2 className="text-xl font-semibold text-ink mb-4">
              Leads Over Time
            </h2>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={analytics.time_series}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E1E9DE" />
                <XAxis dataKey="date" tick={{ fill: "#4B5C48" }} />
                <YAxis tick={{ fill: "#4B5C48" }} />
                <Tooltip
                  contentStyle={tooltipStyle}
                  cursor={{ stroke: "#96A78D", strokeWidth: 1 }}
                />
                <Legend />
                <Line
                  type="monotone"
                  dataKey="count"
                  stroke="#709B88"
                  strokeWidth={3}
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>

          <div className="bg-white/90 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-6">
            <h2 className="text-xl font-semibold text-ink mb-4">
              Leads by Status
            </h2>
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={pieData}
                  cx="50%"
                  cy="50%"
                  labelLine={true}
                  label={({ name, percent }) =>
                    percent > 0 ? `${name}: ${(percent * 100).toFixed(0)}%` : ""
                  }
                  outerRadius={80}
                  fill="#8884d8"
                  dataKey="value"
                >
                  {pieData.map((_entry, index) => (
                    <Cell
                      key={`cell-${index}`}
                      fill={COLORS[index % COLORS.length]}
                    />
                  ))}
                </Pie>
                <Tooltip contentStyle={tooltipStyle} />
                <Legend
                  verticalAlign="bottom"
                  height={36}
                  formatter={(value, entry: any) => {
                    const total = pieData.reduce(
                      (sum, item) => sum + item.value,
                      0
                    );
                    const percent =
                      total > 0
                        ? ((entry.payload.value / total) * 100).toFixed(0)
                        : 0;
                    return `${value} (${percent}%)`;
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white/90 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-6">
          <h2 className="text-xl font-semibold text-ink mb-4">
            Status Breakdown
          </h2>
          <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-4">
            {Object.entries(analytics.lead_counts).map(([status, count]) => (
              <div
                key={status}
                className="text-center bg-brand-softer/40 border border-brand/20 rounded-xl py-4"
              >
                <p className="text-2xl font-semibold text-ink">{count}</p>
                <p className="text-xs font-medium text-ink/60 uppercase tracking-wide">
                  {status}
                </p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
