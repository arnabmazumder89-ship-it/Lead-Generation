import api from "./api";
import { Lead, LeadCreate, LeadUpdate, LeadListResponse } from "../types/Lead";

export const leadService = {
  /**
   * Create a new lead - matches API contract
   * POST /leads
   * Input: name, email, phone, source
   */
  async createLead(leadData: LeadCreate): Promise<Lead> {
    const response = await api.post<Lead>("/leads", leadData);
    return response.data;
  },

  /**
   * Get all leads - matches API contract
   * GET /leads
   * Output: list_of_leads
   */
  async getLeads(
    skip: number = 0,
    limit: number = 100
  ): Promise<LeadListResponse> {
    const response = await api.get<LeadListResponse>("/leads", {
      params: { skip, limit },
    });
    return response.data;
  },

  /**
   * Get a single lead
   * GET /leads/{id}
   */
  async getLead(id: number): Promise<Lead> {
    const response = await api.get<Lead>(`/leads/${id}`);
    return response.data;
  },

  /**
   * Update a lead - matches API contract
   * PUT /leads/{id}
   * Input: status, assigned_to, notes
   */
  async updateLead(id: number, updateData: LeadUpdate): Promise<Lead> {
    const response = await api.put<Lead>(`/leads/${id}`, updateData);
    return response.data;
  },

  /**
   * Delete a lead
   * DELETE /leads/{id}
   */
  async deleteLead(id: number): Promise<void> {
    await api.delete(`/leads/${id}`);
  },
};
