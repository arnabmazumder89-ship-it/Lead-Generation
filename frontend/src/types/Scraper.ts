export interface Scraper {
  id: number;
  tenant_id: number;
  created_by: number;
  name: string;
  description?: string;
  target_url: string;
  scraper_type: string;
  is_active: boolean;
  selectors: Record<string, string>;
  pagination_enabled: boolean;
  pagination_selector?: string;
  max_pages: number;
  auto_import: boolean;
  lead_source: string;
  schedule_enabled: boolean;
  schedule_frequency?: string;
  last_run?: string;
  next_run?: string;
  total_runs: number;
  total_leads_found: number;
  total_leads_imported: number;
  created_at: string;
  updated_at: string;
}

export interface ScraperCreate {
  name: string;
  description?: string;
  target_url: string;
  scraper_type?: string;
  selectors: Record<string, string>;
  pagination_enabled?: boolean;
  pagination_selector?: string;
  max_pages?: number;
  auto_import?: boolean;
  lead_source?: string;
  schedule_enabled?: boolean;
  schedule_frequency?: string;
}

export interface ScraperRun {
  id: number;
  scraper_id: number;
  status: string;
  started_at: string;
  completed_at?: string;
  pages_scraped: number;
  leads_found: number;
  leads_imported: number;
  error_message?: string;
  results?: Array<Record<string, string>>;
  created_at: string;
}

export interface ScraperTestRequest {
  url: string;
  selectors: Record<string, string>;
}
