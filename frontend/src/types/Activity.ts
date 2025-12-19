export enum ActivityType {
  NOTE = "NOTE",
  EMAIL = "EMAIL",
  CALL = "CALL",
  MEETING = "MEETING",
  STATUS_CHANGE = "STATUS_CHANGE",
  ASSIGNMENT = "ASSIGNMENT",
}

export interface Activity {
  id: number;
  lead_id: number;
  user_id: number;
  activity_type: ActivityType;
  content: string;
  extra_data?: Record<string, any>;
  created_at: string;
  user?: {
    id: number;
    name: string;
    email: string;
  };
}

export interface ActivityCreate {
  lead_id: number;
  activity_type: ActivityType;
  content: string;
  extra_data?: Record<string, any>;
}

export interface ActivityListResponse {
  activities: Activity[];
  total: number;
}
