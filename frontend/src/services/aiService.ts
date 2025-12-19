import api from "./api";

export interface AIResponse {
  success: boolean;
  data?: any;
  message?: string;
  ai_enabled: boolean;
}

export const aiService = {
  /**
   * Analyze a lead using Gemini AI
   */
  async analyzeLeadQuality(leadId: number): Promise<AIResponse> {
    const response = await api.post<AIResponse>("/ai/analyze-lead", {
      lead_id: leadId,
    });
    return response.data;
  },

  /**
   * Analyze a pain point description
   */
  async analyzePainPoint(painPointText: string): Promise<AIResponse> {
    const response = await api.post<AIResponse>("/ai/analyze-pain-point", {
      pain_point_text: painPointText,
    });
    return response.data;
  },

  /**
   * Generate personalized email for a lead
   */
  async generateEmail(
    leadId: number,
    context: string = "welcome"
  ): Promise<AIResponse> {
    const response = await api.post<AIResponse>("/ai/generate-email", {
      lead_id: leadId,
      context: context,
    });
    return response.data;
  },

  /**
   * Get AI-powered next action suggestions
   */
  async suggestNextAction(leadId: number): Promise<AIResponse> {
    const response = await api.post<AIResponse>("/ai/suggest-action", {
      lead_id: leadId,
    });
    return response.data;
  },

  /**
   * Check AI service status
   */
  async getStatus(): Promise<any> {
    const response = await api.get("/ai/status");
    return response.data;
  },

  /**
   * Search leads using natural language query
   */
  async searchLeads(query: string): Promise<AIResponse> {
    const response = await api.post<AIResponse>("/ai/search-leads", {
      query: query,
    });
    return response.data;
  },

  /**
   * Find potential leads on the web for your product
   */
  async findWebLeads(
    productDescription: string,
    targetCriteria?: string
  ): Promise<AIResponse> {
    const response = await api.post<AIResponse>("/ai/find-web-leads", {
      product_description: productDescription,
      target_criteria: targetCriteria,
    });
    return response.data;
  },

  /**
   * Send cold email campaign to discovered leads
   */
  async sendColdEmailCampaign(data: {
    lead_ids?: number[];
    target_companies?: any[];
    email_subject: string;
    email_template: string;
    campaign_name?: string;
    sender_name?: string;
    telegram_chat_id?: string;
    admin_email?: string;
  }): Promise<AIResponse> {
    const response = await api.post<AIResponse>(
      "/ai/send-cold-email-campaign",
      data
    );
    return response.data;
  },
};
