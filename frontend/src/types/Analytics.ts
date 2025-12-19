export interface AnalyticsOverview {
  conversion_rate: number;
  lead_counts: Record<string, number>;
  time_series: Array<{
    date: string;
    count: number;
  }>;
}
