export type LeadStatus =
  | "NEW"
  | "CONTACTED"
  | "QUALIFIED"
  | "DEMO_BOOKED"
  | "PILOT"
  | "CONVERTED"
  | "LOST";

export interface Lead {
  id: number;
  name: string;
  email: string;
  phone: string;
  source: string;
  company_size?: number;
  status: LeadStatus;
  lead_score: number;
  assigned_to: number | null;
  notes?: string;
  created_at: string;
}

export interface LeadCreate {
  name: string;
  email: string;
  phone: string;
  source: string;
  company_size?: number;
  status?: LeadStatus;
}

export interface LeadUpdate {
  status?: LeadStatus;
  assigned_to?: number;
  notes?: string;
}

export interface LeadListResponse {
  leads: Lead[];
  total: number;
}
