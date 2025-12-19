import api from "./api";
import {
  Activity,
  ActivityCreate,
  ActivityListResponse,
} from "../types/Activity";

export const activityService = {
  getLeadActivities: async (leadId: number): Promise<Activity[]> => {
    const response = await api.get<ActivityListResponse>(
      `/activities/lead/${leadId}`
    );
    return response.data.activities;
  },

  createActivity: async (data: ActivityCreate): Promise<Activity> => {
    const response = await api.post<Activity>("/activities", data);
    return response.data;
  },
};
