import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { leadService } from "../services/leadService";
import { LeadCreate, LeadUpdate } from "../types/Lead";

// Query keys
export const leadKeys = {
  all: ["leads"] as const,
  lists: () => [...leadKeys.all, "list"] as const,
  list: (filters: { skip?: number; limit?: number }) =>
    [...leadKeys.lists(), filters] as const,
  details: () => [...leadKeys.all, "detail"] as const,
  detail: (id: number) => [...leadKeys.details(), id] as const,
};

// Get all leads
export const useLeads = (skip = 0, limit = 100) => {
  return useQuery({
    queryKey: leadKeys.list({ skip, limit }),
    queryFn: () => leadService.getLeads(skip, limit),
  });
};

// Get single lead
export const useLead = (id: number) => {
  return useQuery({
    queryKey: leadKeys.detail(id),
    queryFn: () => leadService.getLead(id),
    enabled: !!id,
  });
};

/**
 * Force the leads list to refetch.
 *
 * For the paths that bring leads in without going through a mutation here —
 * the CSV import panel, the web lead finder, the platform searches. They post
 * straight to the API, so nothing invalidated this cache; with a 5-minute
 * staleTime and refetchOnWindowFocus off, the Leads page kept serving its
 * cached (often empty) list long after an import had actually succeeded, which
 * reads as "the import did nothing".
 */
export const useRefreshLeads = () => {
  const queryClient = useQueryClient();
  return () => {
    queryClient.invalidateQueries({ queryKey: leadKeys.all });
    // The dashboard and analytics are derived from the same rows.
    queryClient.invalidateQueries({ queryKey: ["analytics"] });
  };
};

// Create lead mutation
export const useCreateLead = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (leadData: LeadCreate) => leadService.createLead(leadData),
    onSuccess: () => {
      // Invalidate and refetch leads list
      queryClient.invalidateQueries({ queryKey: leadKeys.lists() });
    },
  });
};

// Update lead mutation
export const useUpdateLead = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: LeadUpdate }) =>
      leadService.updateLead(id, data),
    onSuccess: (updatedLead) => {
      // Update the specific lead in cache
      queryClient.setQueryData(leadKeys.detail(updatedLead.id), updatedLead);
      // Invalidate lists to refetch
      queryClient.invalidateQueries({ queryKey: leadKeys.lists() });
    },
  });
};

// Delete lead mutation
export const useDeleteLead = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: number) => leadService.deleteLead(id),
    onSuccess: (_, deletedId) => {
      // Remove from cache
      queryClient.removeQueries({ queryKey: leadKeys.detail(deletedId) });
      // Invalidate lists
      queryClient.invalidateQueries({ queryKey: leadKeys.lists() });
    },
  });
};
