import api from "./api";
import {
  Scraper,
  ScraperCreate,
  ScraperRun,
  ScraperTestRequest,
} from "../types/Scraper";

export const scraperService = {
  /**
   * Get all scrapers
   */
  async listScrapers(): Promise<{
    success: boolean;
    total: number;
    scrapers: Scraper[];
  }> {
    const response = await api.get("/scrapers");
    return response.data;
  },

  /**
   * Get scraper by ID
   */
  async getScraper(id: number): Promise<Scraper> {
    const response = await api.get(`/scrapers/${id}`);
    return response.data;
  },

  /**
   * Create new scraper
   */
  async createScraper(data: ScraperCreate): Promise<Scraper> {
    const response = await api.post("/scrapers", data);
    return response.data;
  },

  /**
   * Update scraper
   */
  async updateScraper(
    id: number,
    data: Partial<ScraperCreate>
  ): Promise<Scraper> {
    const response = await api.put(`/scrapers/${id}`, data);
    return response.data;
  },

  /**
   * Delete scraper
   */
  async deleteScraper(id: number): Promise<void> {
    await api.delete(`/scrapers/${id}`);
  },

  /**
   * Test selectors on a URL
   */
  async testSelectors(data: ScraperTestRequest): Promise<{
    success: boolean;
    results_count?: number;
    preview?: Array<Record<string, string>>;
    message: string;
    error?: string;
  }> {
    const response = await api.post("/scrapers/test", data);
    return response.data;
  },

  /**
   * Run a scraper
   */
  async runScraper(scraperId: number, maxPages?: number): Promise<ScraperRun> {
    const response = await api.post("/scrapers/run", {
      scraper_id: scraperId,
      max_pages: maxPages,
    });
    return response.data;
  },

  /**
   * Get scraper run history
   */
  async getScraperRuns(scraperId: number): Promise<ScraperRun[]> {
    const response = await api.get(`/scrapers/${scraperId}/runs`);
    return response.data;
  },

  /**
   * Get run details
   */
  async getRunDetails(runId: number): Promise<ScraperRun> {
    const response = await api.get(`/scrapers/runs/${runId}`);
    return response.data;
  },
};
