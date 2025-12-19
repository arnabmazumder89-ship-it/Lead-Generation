import axios from "axios";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

export interface Platform {
  name: string;
  type: string;
  category: string;
  tier: string;
  configured: boolean;
  requires_api_key: boolean;
  features: string[];
}

export interface PlatformSearchRequest {
  platforms: string[];
  query: string;
  max_results_per_platform?: number;
  auto_import?: boolean;
  target_criteria?: string;
}

export interface PlatformSearchResponse {
  success: boolean;
  platforms_searched: string[];
  total_leads_found: number;
  total_leads_imported: number;
  results_by_platform: Record<string, number>;
  import_batch_id?: string;
  message: string;
}

export const platformService = {
  /**
   * Get list of all available platforms
   */
  async listPlatforms(): Promise<{
    success: boolean;
    total_platforms: number;
    configured_platforms: number;
    platforms: Record<string, Platform>;
    categories: Record<string, string[]>;
  }> {
    const token = localStorage.getItem("token");
    const response = await axios.get(`${API_URL}/platforms/list`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    return response.data;
  },

  /**
   * Search multiple platforms for leads
   */
  async searchPlatforms(
    request: PlatformSearchRequest
  ): Promise<PlatformSearchResponse> {
    const token = localStorage.getItem("token");
    const response = await axios.post(`${API_URL}/platforms/search`, request, {
      headers: { Authorization: `Bearer ${token}` },
    });
    return response.data;
  },

  /**
   * Search Apollo.io specifically
   */
  async searchApollo(params: {
    titles: string[];
    company_sizes: string[];
    max_pages?: number;
    auto_import?: boolean;
  }): Promise<any> {
    const token = localStorage.getItem("token");
    const response = await axios.post(
      `${API_URL}/platforms/apollo/search`,
      params,
      {
        headers: { Authorization: `Bearer ${token}` },
      }
    );
    return response.data;
  },

  /**
   * Search Upwork
   */
  async searchUpwork(params: {
    query?: string;
    min_budget?: number;
    auto_import?: boolean;
  }): Promise<any> {
    const token = localStorage.getItem("token");
    const response = await axios.post(
      `${API_URL}/platforms/upwork/search`,
      null,
      {
        params,
        headers: { Authorization: `Bearer ${token}` },
      }
    );
    return response.data;
  },

  /**
   * Search Freelancer.com
   */
  async searchFreelancer(params: {
    query?: string;
    min_budget?: number;
    auto_import?: boolean;
  }): Promise<any> {
    const token = localStorage.getItem("token");
    const response = await axios.post(
      `${API_URL}/platforms/freelancer/search`,
      null,
      {
        params,
        headers: { Authorization: `Bearer ${token}` },
      }
    );
    return response.data;
  },

  /**
   * Search RemoteOK
   */
  async searchRemoteOK(params: {
    tag?: string;
    auto_import?: boolean;
  }): Promise<any> {
    const token = localStorage.getItem("token");
    const response = await axios.post(
      `${API_URL}/platforms/remoteok/search`,
      null,
      {
        params,
        headers: { Authorization: `Bearer ${token}` },
      }
    );
    return response.data;
  },

  /**
   * Search We Work Remotely
   */
  async searchWeWorkRemotely(params: {
    category?: string;
    auto_import?: boolean;
  }): Promise<any> {
    const token = localStorage.getItem("token");
    const response = await axios.post(
      `${API_URL}/platforms/weworkremotely/search`,
      null,
      {
        params,
        headers: { Authorization: `Bearer ${token}` },
      }
    );
    return response.data;
  },
};
