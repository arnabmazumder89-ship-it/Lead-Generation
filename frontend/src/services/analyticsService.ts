import api from "./api";
import {
  AnalyticsOverview,
  ConversionBySource,
  LeadScoreDistribution,
  TimeToConversion,
} from "../types/Analytics";

export const analyticsService = {
  /**
   * Get analytics overview - matches API contract
   * GET /analytics/overview
   * Output: conversion_rate, lead_counts, time_series
   */
  async getOverview(): Promise<AnalyticsOverview> {
    const response = await api.get<AnalyticsOverview>("/analytics/overview");
    return response.data;
  },

  /**
   * Get conversion rates by lead source
   * GET /analytics/conversion-by-source
   */
  async getConversionBySource(): Promise<ConversionBySource[]> {
    const response = await api.get<ConversionBySource[]>(
      "/analytics/conversion-by-source"
    );
    return response.data;
  },

  /**
   * Get lead score distribution
   * GET /analytics/lead-score-distribution
   */
  async getLeadScoreDistribution(): Promise<LeadScoreDistribution[]> {
    const response = await api.get<LeadScoreDistribution[]>(
      "/analytics/lead-score-distribution"
    );
    return response.data;
  },

  /**
   * Get average time to conversion
   * GET /analytics/time-to-conversion
   */
  async getTimeToConversion(): Promise<TimeToConversion> {
    const response = await api.get<TimeToConversion>(
      "/analytics/time-to-conversion"
    );
    return response.data;
  },
};
