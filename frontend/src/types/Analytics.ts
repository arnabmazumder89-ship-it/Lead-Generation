export interface AnalyticsOverview {
  conversion_rate: number;
  lead_counts: Record<string, number>;
  time_series: Array<{
    date: string;
    count: number;
  }>;
}

export interface ConversionBySource {
  source: string;
  total_leads: number;
  converted: number;
  conversion_rate: number;
}

export interface LeadScoreDistribution {
  score_range: string;
  count: number;
  converted: number;
  conversion_rate: number;
}

export interface TimeToConversion {
  average_days: number;
  median_days: number;
  total_conversions: number;
}
