import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { activityService } from "../services/activityService";
import { ActivityCreate } from "../types/Activity";

export const useLeadActivities = (leadId: number) => {
  return useQuery({
    queryKey: ["activities", leadId],
    queryFn: () => activityService.getLeadActivities(leadId),
    enabled: !!leadId,
  });
};

export const useCreateActivity = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: ActivityCreate) => activityService.createActivity(data),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({
        queryKey: ["activities", variables.lead_id],
      });
    },
  });
};
