import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  tenantService,
  TenantCreate,
  TenantUpdate,
} from "../services/tenantService";

// Query keys
export const tenantKeys = {
  all: ["tenants"] as const,
  current: () => [...tenantKeys.all, "current"] as const,
  usage: () => [...tenantKeys.all, "usage"] as const,
  members: () => [...tenantKeys.all, "members"] as const,
};

// Get current tenant
export const useCurrentTenant = () => {
  return useQuery({
    queryKey: tenantKeys.current(),
    queryFn: () => tenantService.getCurrentTenant(),
    staleTime: 1000 * 60 * 5, // 5 minutes
  });
};

// Get tenant usage stats
export const useTenantUsage = () => {
  return useQuery({
    queryKey: tenantKeys.usage(),
    queryFn: () => tenantService.getUsageStats(),
    staleTime: 1000 * 60 * 1, // 1 minute (refresh more frequently)
  });
};

// Get tenant members
export const useTenantMembers = () => {
  return useQuery({
    queryKey: tenantKeys.members(),
    queryFn: () => tenantService.listMembers(),
    staleTime: 1000 * 60 * 5,
  });
};

// Create tenant mutation
export const useCreateTenant = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: TenantCreate) => tenantService.createTenant(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: tenantKeys.current() });
    },
  });
};

// Update tenant mutation
export const useUpdateTenant = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: TenantUpdate) => tenantService.updateTenant(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: tenantKeys.current() });
    },
  });
};

// Invite user mutation
export const useInviteUser = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: {
      email: string;
      role: "owner" | "admin" | "member" | "viewer";
    }) => tenantService.inviteUser(data.email, data.role),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: tenantKeys.members() });
    },
  });
};

// Remove member mutation
export const useRemoveMember = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (userId: number) => tenantService.removeMember(userId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: tenantKeys.members() });
    },
  });
};

// Upgrade plan mutation
export const useUpgradePlan = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (plan: "pro" | "enterprise") => tenantService.upgradePlan(plan),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: tenantKeys.current() });
      queryClient.invalidateQueries({ queryKey: tenantKeys.usage() });
    },
  });
};

// Export all as object for backward compatibility
export const tenantQuery = {
  useCurrentTenant,
  useTenantUsage,
  useMembers: useTenantMembers,
  useCreateTenant,
  useUpdateTenant,
  useInviteUser,
  useRemoveMember,
  useUpgradePlan,
};
