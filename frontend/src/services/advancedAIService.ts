import api from "./api";
import { AIResponse } from "./aiService";

// ========== Advanced AI Service ==========

export const advancedAIService = {
  /**
   * Enrich lead with AI-powered business intelligence
   */
  async enrichLead(leadId: number): Promise<AIResponse> {
    const response = await api.post<AIResponse>("/ai/advanced/enrich-lead", {
      lead_id: leadId,
    });
    return response.data;
  },

  /**
   * Generate content (email, blog, social media, etc.)
   */
  async generateContent(data: {
    content_type:
      | "email"
      | "blog_post"
      | "social_media"
      | "case_study"
      | "sales_script";
    topic: string;
    tone?: string;
    length?: "short" | "medium" | "long";
    target_audience?: string;
  }): Promise<AIResponse> {
    const response = await api.post<AIResponse>(
      "/ai/advanced/generate-content",
      {
        content_type: data.content_type,
        topic: data.topic,
        tone: data.tone || "professional",
        length: data.length || "medium",
        target_audience: data.target_audience || "business professionals",
      }
    );
    return response.data;
  },

  /**
   * Analyze sentiment of text
   */
  async analyzeSentiment(text: string): Promise<AIResponse> {
    const response = await api.post<AIResponse>(
      "/ai/advanced/analyze-sentiment",
      {
        text: text,
      }
    );
    return response.data;
  },

  /**
   * Generate email drip campaign sequence
   */
  async generateEmailSequence(data: {
    leadId: number;
    campaignGoal: string;
    numEmails?: number;
  }): Promise<AIResponse> {
    const response = await api.post<AIResponse>(
      "/ai/advanced/generate-email-sequence",
      {
        lead_id: data.leadId,
        campaign_goal: data.campaignGoal,
        num_emails: data.numEmails || 3,
      }
    );
    return response.data;
  },

  /**
   * Handle sales objections
   */
  async handleObjection(
    objection: string,
    leadId?: number
  ): Promise<AIResponse> {
    const response = await api.post<AIResponse>(
      "/ai/advanced/handle-objection",
      {
        objection: objection,
        lead_id: leadId,
      }
    );
    return response.data;
  },

  /**
   * Generate competitive intelligence
   */
  async getCompetitiveIntel(
    competitorName: string,
    yourProduct: string
  ): Promise<AIResponse> {
    const response = await api.post<AIResponse>(
      "/ai/advanced/competitive-intel",
      {
        competitor_name: competitorName,
        your_product: yourProduct,
      }
    );
    return response.data;
  },

  /**
   * Bulk score leads
   */
  async bulkScoreLeads(leadIds: number[]): Promise<AIResponse> {
    const response = await api.post<AIResponse>(
      "/ai/advanced/bulk-score-leads",
      {
        lead_ids: leadIds,
      }
    );
    return response.data;
  },

  /**
   * List AI conversations
   */
  async listConversations(
    limit: number = 50,
    conversationType?: string
  ): Promise<AIResponse> {
    const params = new URLSearchParams({ limit: limit.toString() });
    if (conversationType) {
      params.append("conversation_type", conversationType);
    }
    const response = await api.get<AIResponse>(
      `/ai/advanced/conversations?${params}`
    );
    return response.data;
  },

  /**
   * Get AI usage statistics
   */
  async getUsageStats(): Promise<AIResponse> {
    const response = await api.get<AIResponse>("/ai/advanced/usage-stats");
    return response.data;
  },
};
