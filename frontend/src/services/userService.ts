import api from "./api";
import { User, UserCreate, UserListResponse } from "../types/User";

export const userService = {
  getAllUsers: async (): Promise<User[]> => {
    const response = await api.get<UserListResponse>("/users");
    return response.data.users || response.data;
  },

  createUser: async (data: UserCreate): Promise<User> => {
    const response = await api.post<User>("/users", data);
    return response.data;
  },

  getCurrentUser: async (): Promise<User> => {
    const response = await api.get<User>("/users/me");
    return response.data;
  },
};
