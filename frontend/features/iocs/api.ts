import { api } from "@/lib/api-client";
import type {
  EntityFilters,
  IOCFilters,
  IOCItem,
  IOCStats,
  PaginatedResponse,
  ThreatEntity,
} from "./types";

function appendIocFilters(params: URLSearchParams, filters: IOCFilters) {
  if (filters.page) params.set("page", String(filters.page));
  if (filters.page_size) params.set("page_size", String(filters.page_size));
  if (filters.ioc_type) params.set("ioc_type", filters.ioc_type);
  if (filters.value_search) params.set("value_search", filters.value_search);
  if (filters.article_id) params.set("article_id", filters.article_id);
  if (filters.source_id) params.set("source_id", filters.source_id);
  if (filters.first_seen_from)
    params.set("first_seen_from", filters.first_seen_from);
  if (filters.first_seen_to) params.set("first_seen_to", filters.first_seen_to);
  if (typeof filters.min_confidence === "number") {
    params.set("min_confidence", String(filters.min_confidence));
  }
  if (typeof filters.max_confidence === "number") {
    params.set("max_confidence", String(filters.max_confidence));
  }
  if (filters.malicious_only) params.set("malicious_only", "true");
  if (filters.include_whitelisted) params.set("include_whitelisted", "true");
  if (filters.sort_by) params.set("sort_by", filters.sort_by);
  if (filters.sort_order) params.set("sort_order", filters.sort_order);
}

export async function listIocsApi(
  filters: IOCFilters = {},
): Promise<PaginatedResponse<IOCItem>> {
  const params = new URLSearchParams();
  appendIocFilters(params, filters);
  const qs = params.toString();
  return api.get<PaginatedResponse<IOCItem>>(`/iocs${qs ? `?${qs}` : ""}`);
}

export async function getIocStatsApi(
  filters: IOCFilters = {},
): Promise<IOCStats> {
  const params = new URLSearchParams();
  appendIocFilters(params, filters);
  const qs = params.toString();
  return api.get<IOCStats>(`/iocs/stats${qs ? `?${qs}` : ""}`);
}

export async function exportIocsApi(
  filters: IOCFilters = {},
): Promise<IOCItem[]> {
  const params = new URLSearchParams();
  appendIocFilters(params, filters);
  if (!filters.page_size) params.set("limit", "5000");
  const qs = params.toString();
  return api.get<IOCItem[]>(`/iocs/export${qs ? `?${qs}` : ""}`);
}

export async function getIocApi(iocId: string): Promise<IOCItem> {
  return api.get<IOCItem>(`/iocs/${iocId}`);
}

export async function listEntitiesApi(
  filters: EntityFilters = {},
): Promise<PaginatedResponse<ThreatEntity>> {
  const params = new URLSearchParams();
  if (filters.page) params.set("page", String(filters.page));
  if (filters.page_size) params.set("page_size", String(filters.page_size));
  if (filters.entity_type) params.set("entity_type", filters.entity_type);
  if (filters.article_id) params.set("article_id", filters.article_id);
  const qs = params.toString();
  return api.get<PaginatedResponse<ThreatEntity>>(
    `/iocs/entities${qs ? `?${qs}` : ""}`,
  );
}

export async function listWhitelistedIocsApi(
  page = 1,
  pageSize = 20,
): Promise<PaginatedResponse<IOCItem>> {
  const params = new URLSearchParams();
  params.set("page", String(page));
  params.set("page_size", String(pageSize));
  return api.get<PaginatedResponse<IOCItem>>(
    `/iocs/whitelist?${params.toString()}`,
  );
}

export async function whitelistIocApi(
  iocId: string,
): Promise<{ id: string; is_whitelisted: boolean }> {
  return api.post<{ id: string; is_whitelisted: boolean }>(
    `/iocs/${iocId}/whitelist`,
  );
}

export async function unwhitelistIocApi(
  iocId: string,
): Promise<{ id: string; is_whitelisted: boolean }> {
  return api.delete<{ id: string; is_whitelisted: boolean }>(
    `/iocs/${iocId}/whitelist`,
  );
}
