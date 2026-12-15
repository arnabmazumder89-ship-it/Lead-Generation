import { useQuery } from "@tanstack/react-query";
import { analyticsService } from "../services/analyticsService";
import {
  AnalyticsOverview,
  ConversionBySource,
  LeadScoreDistribution,
  TimeToConversion,
} from "../types/Analytics";

/**
 * One query per endpoint, deliberately.
 *
 * These used to be a single `Promise.all`, which meant any one endpoint
 * failing blanked the whole screen — the three charts that would have
 * rendered fine went down with it. Separate queries let each panel report its
 * own state and retry on its own.
 */
export const analyticsKeys = {
  all: ["analytics"] as const,
  overview: () => [...analyticsKeys.all, "overview"] as const,
  conversionBySource: () =>
    [...analyticsKeys.all, "conversion-by-source"] as const,
  scoreDistribution: () =>
    [...analyticsKeys.all, "score-distribution"] as const,
  timeToConversion: () => [...analyticsKeys.all, "time-to-conversion"] as const,
};

// Analytics is derived from leads, so it goes stale as soon as the pipeline
// moves. Shorter than the 5-minute global default.
const STALE_TIME = 1000 * 60;

export const useAnalyticsOverview = () =>
  useQuery<AnalyticsOverview>({
    queryKey: analyticsKeys.overview(),
    queryFn: () => analyticsService.getOverview(),
    staleTime: STALE_TIME,
  });

export const useConversionBySource = () =>
  useQuery<ConversionBySource[]>({
    queryKey: analyticsKeys.conversionBySource(),
    queryFn: () => analyticsService.getConversionBySource(),
    staleTime: STALE_TIME,
  });

export const useLeadScoreDistribution = () =>
  useQuery<LeadScoreDistribution[]>({
    queryKey: analyticsKeys.scoreDistribution(),
    queryFn: () => analyticsService.getLeadScoreDistribution(),
    staleTime: STALE_TIME,
  });

export const useTimeToConversion = () =>
  useQuery<TimeToConversion>({
    queryKey: analyticsKeys.timeToConversion(),
    queryFn: () => analyticsService.getTimeToConversion(),
    staleTime: STALE_TIME,
  });
