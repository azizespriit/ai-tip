import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  getDashboardDistributionApi,
  getDashboardStatsApi,
  getPipelineHealthApi,
  reprocessArticlesApi,
} from "./api";

export function useDashboardStats() {
  return useQuery({
    queryKey: ["dashboard", "stats"],
    queryFn: getDashboardStatsApi,
    retry: false,
  });
}

export function useDashboardDistribution() {
  return useQuery({
    queryKey: ["dashboard", "distribution"],
    queryFn: getDashboardDistributionApi,
    retry: false,
  });
}

export function usePipelineHealth() {
  return useQuery({
    queryKey: ["dashboard", "pipeline-health"],
    queryFn: getPipelineHealthApi,
    refetchInterval: 30_000,
    retry: false,
  });
}

export function useReprocessArticles() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (statusFilter?: string) => reprocessArticlesApi(statusFilter),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["dashboard", "pipeline-health"] });
      qc.invalidateQueries({ queryKey: ["dashboard", "stats"] });
    },
  });
}
