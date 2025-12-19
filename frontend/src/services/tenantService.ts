import api from "./api";

// ========== Types ==========

export interface Tenant {
  id: number;
  company_name: string;
  slug: string;
  subscription_plan: "free" | "pro" | "enterprise";
  subscription_status: string;
  ai_requests_limit: number;
  ai_requests_used: number;
  ai_requests_remaining: number;
  storage_limit_mb: number;
  max_users: number;
  max_leads: number;
  is_active: boolean;
  created_at: string;
}

export interface TenantCreate {
  company_name: string;
  slug: string;
  billing_email: string;
}

export interface TenantUpdate {
  company_name?: string;
  billing_email?: string;
  settings?: Record<string, any>;
}

export interface TenantUsage {
  ai_requests_used: number;
  ai_requests_limit: number;
  ai_requests_remaining: number;
  storage_used_mb: number;
  storage_limit_mb: number;
  total_users: number;
  max_users: number;
  total_leads: number;
  max_leads: number;
  plan: string;
}

export interface TenantMember {
  id: number;
  name: string;
  email: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

// ========== Service ==========

export const tenantService = {
  /**
   * Create a new tenant
   */
  async createTenant(data: {
    company_name: string;
    slug: string;
    billing_email: string;
    subscription_plan?: "free" | "pro" | "enterprise";
  }): Promise<Tenant> {
    const response = await api.post<Tenant>("/tenants/", data);
    return response.data;
  },

  /**
   * Get current tenant information
   */
  async getCurrentTenant(): Promise<Tenant> {
    const response = await api.get<Tenant>("/tenants/current");
    return response.data;
  },

  /**
   * Update current tenant
   */
  async updateTenant(data: {
    company_name?: string;
    billing_email?: string;
    support_email?: string;
    phone?: string;
    address_line1?: string;
    address_line2?: string;
    city?: string;
    state?: string;
    country?: string;
    postal_code?: string;
  }): Promise<Tenant> {
    const response = await api.patch<Tenant>("/tenants/current", data);
    return response.data;
  },

  /**
   * Get tenant usage statistics
   */
  async getUsageStats(): Promise<TenantUsage> {
    const response = await api.get<TenantUsage>("/tenants/usage");
    return response.data;
  },

  /**
   * Invite user to tenant
   */
  async inviteUser(
    email: string,
    role: "owner" | "admin" | "member" | "viewer" = "member"
  ): Promise<any> {
    const response = await api.post("/tenants/invite", { email, role });
    return response.data;
  },

  /**
   * List all tenant members
   */
  async listMembers(): Promise<TenantMember[]> {
    const response = await api.get<TenantMember[]>("/tenants/members");
    return response.data;
  },

  /**
   * Remove member from tenant
   */
  async removeMember(userId: number): Promise<void> {
    await api.delete(`/tenants/members/${userId}`);
  },

  /**
   * Upgrade subscription plan
   */
  async upgradePlan(newPlan: "pro" | "enterprise"): Promise<Tenant> {
    const response = await api.post<Tenant>("/tenants/upgrade", {
      new_plan: newPlan,
    });
    return response.data;
  },
};
