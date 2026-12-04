import { api } from "@/lib/api-client";

import type {
  DashboardStats,
  PipelineHealth,
  SeverityDistribution,
} from "./types";

export async function getDashboardStatsApi(): Promise<DashboardStats> {
  return api.get<DashboardStats>("/cti/stats");
}

export async function getDashboardDistributionApi(): Promise<SeverityDistribution> {
  const stats = await api.get<DashboardStats>("/cti/stats");
  return {
    critical: stats.critical_threats,
    high: stats.high_threats,
    medium: stats.medium_threats,
    low: stats.low_threats,
  };
}

export async function getPipelineHealthApi(): Promise<PipelineHealth> {
  return api.get<PipelineHealth>("/cti/pipeline/health");
}

export async function reprocessArticlesApi(
  statusFilter: string = "failed",
): Promise<{ message: string }> {
  void statusFilter;
  return {
    message:
      "Reprocess endpoint is not available in the current backend CTI contract.",
  };
}
