import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { advancedAIService } from "../services/advancedAIService";

// Query keys
export const aiKeys = {
  all: ["ai"] as const,
  conversations: () => [...aiKeys.all, "conversations"] as const,
  usage: () => [...aiKeys.all, "usage"] as const,
};

// Get AI conversations
export const useAIConversations = (limit = 50) => {
  return useQuery({
    queryKey: [...aiKeys.conversations(), limit],
    queryFn: () => advancedAIService.listConversations(limit),
    staleTime: 1000 * 60 * 5,
  });
};

// Get AI usage stats
export const useAIUsageStats = () => {
  return useQuery({
    queryKey: aiKeys.usage(),
    queryFn: () => advancedAIService.getUsageStats(),
    staleTime: 1000 * 60 * 1, // Refresh every minute
  });
};

// Enrich lead mutation
export const useEnrichLead = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (leadId: number) => advancedAIService.enrichLead(leadId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: aiKeys.usage() });
      queryClient.invalidateQueries({ queryKey: aiKeys.conversations() });
    },
  });
};

// Generate content mutation
export const useGenerateContent = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: {
      content_type: string;
      topic: string;
      context?: string;
    }) =>
      advancedAIService.generateContent({
        content_type: data.content_type as any,
        topic: data.topic,
        tone: data.context,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: aiKeys.usage() });
    },
  });
};

// Analyze sentiment mutation
export const useAnalyzeSentiment = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (text: string) => advancedAIService.analyzeSentiment(text),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: aiKeys.usage() });
    },
  });
};

// Generate email sequence mutation
export const useGenerateEmailSequence = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: {
      leadId: number;
      campaign_goal: string;
      num_emails: number;
      lead_context?: string;
    }) =>
      advancedAIService.generateEmailSequence({
        leadId: data.leadId,
        campaignGoal: data.campaign_goal,
        numEmails: data.num_emails,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: aiKeys.usage() });
    },
  });
};

// Handle objection mutation
export const useHandleObjection = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: { objection: string; leadId?: number }) =>
      advancedAIService.handleObjection(data.objection, data.leadId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: aiKeys.usage() });
    },
  });
};

// Get competitive intelligence mutation
export const useGetCompetitiveIntel = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: { competitor_name: string; your_product: string }) =>
      advancedAIService.getCompetitiveIntel(
        data.competitor_name,
        data.your_product
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: aiKeys.usage() });
    },
  });
};

// Bulk score leads mutation
export const useBulkScoreLeads = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (leadIds: number[]) =>
      advancedAIService.bulkScoreLeads(leadIds),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: aiKeys.usage() });
    },
  });
};
