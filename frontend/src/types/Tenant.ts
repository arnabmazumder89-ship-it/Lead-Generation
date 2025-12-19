export enum SubscriptionPlan {
  FREE = "FREE",
  STARTER = "STARTER",
  PROFESSIONAL = "PROFESSIONAL",
  ENTERPRISE = "ENTERPRISE",
}

export enum TenantRole {
  OWNER = "OWNER",
  ADMIN = "ADMIN",
  MEMBER = "MEMBER",
}

export interface Tenant {
  id: number;
  company_name: string;
  slug: string;
  subscription_plan: SubscriptionPlan;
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

export interface TenantMember {
  id: number;
  name: string;
  email: string;
  role: TenantRole;
  joined_at: string;
}

export interface InviteUserRequest {
  email: string;
  role: TenantRole;
}

export interface Invitation {
  id: number;
  email: string;
  role: TenantRole;
  invitation_token: string;
  expires_at: string;
  created_at: string;
}
