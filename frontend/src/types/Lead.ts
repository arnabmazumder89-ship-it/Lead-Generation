export type LeadStatus =
  | "NEW"
  | "CONTACTED"
  | "QUALIFIED"
  | "DEMO_BOOKED"
  | "PILOT"
  | "CONVERTED"
  | "LOST";

export interface ScoreReason {
  axis: "reachability" | "fit" | "intent";
  label: string;
  points: number;
  good: boolean;
}

export interface ScoreBreakdown {
  overall: number;
  reachability: number;
  fit: number;
  intent: number;
  summary: string;
  reasons: ScoreReason[];
}

export interface Lead {
  id: number;
  name: string;
  email: string;
  phone: string;
  source: string;
  company_size?: number;
  status: LeadStatus;
  lead_score: number;
  score_breakdown?: ScoreBreakdown | null;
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
  // null clears the assignment. undefined would be dropped by JSON.stringify,
  // which the API reads as "leave unchanged".
  assigned_to?: number | null;
  notes?: string;
}

export interface LeadListResponse {
  leads: Lead[];
  total: number;
}
