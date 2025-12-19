export interface User {
  id: number;
  name: string;
  email: string;
  role?: "admin" | "sales";
  is_active?: boolean;
  created_at: string;
}

export interface UserCreate {
  name: string;
  email: string;
  password: string;
}

export interface UserListResponse {
  users: User[];
  total?: number;
}

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
}
