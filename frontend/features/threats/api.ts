import { api } from "@/lib/api-client";
import type {
  ArticleDetail,
  ArticleFilters,
  ArticleSummary,
  ArticleListItem,
  CTISource,
  CTISourceCreate,
  CTISourceFilters,
  CTISourceUpdate,
  CTISourceBulkUpdateRequest,
  CTISourceBulkUpdateResponse,
  CTISourceBulkDeleteResponse,
  IngestionJobBulkDeleteResponse,
  IngestTriggerResponse,
  IngestionJob,
  PaginatedResponse,
  Remediation,
  RemediationFilters,
  RemediationListItem,
  RemediationUpdate,
  ScoreDetailFilters,
  ScoreFilters,
  ScoreRequestScope,
  SeverityDistribution,
  ThreatScore,
  ThreatScoreBatchResponse,
  ThreatScoreExplanation,
  ThreatScoreWithMatches,
} from "./types";

// ── CTI Sources (Admin) ──────────────────────────────────────

export async function listSourcesApi(
  filters: CTISourceFilters = {},
): Promise<CTISource[]> {
  const params = new URLSearchParams();
  if (filters.search) params.set("search", filters.search);
  if (filters.source_type) params.set("source_type", filters.source_type);
  if (filters.trust_level) params.set("trust_level", filters.trust_level);
  if (filters.is_active !== undefined)
    params.set("is_active", String(filters.is_active));
  const qs = params.toString();
  const response = await api.get<{ items: CTISource[] }>(
    `/cti/sources${qs ? `?${qs}` : ""}`,
  );
  return response.items;
}

export async function bulkUpdateSourcesApi(
  request: CTISourceBulkUpdateRequest,
): Promise<CTISourceBulkUpdateResponse> {
  let updated = 0;
  const errors: string[] = [];

  for (const item of request.updates) {
    try {
      await updateSourceApi(item.source_id, item.update);
      updated += 1;
    } catch (error) {
      const message =
        error instanceof Error ? error.message : `Update failed for source ${item.source_id}`;
      errors.push(message);
    }
  }

  return {
    requested: request.updates.length,
    updated,
    failed: request.updates.length - updated,
    errors,
    message:
      request.updates.length === updated
        ? "All sources updated successfully"
        : `${updated}/${request.updates.length} source updates succeeded`,
  };
}

export async function bulkDeleteSourcesApi(
  sourceIds: string[],
): Promise<CTISourceBulkDeleteResponse> {
  let deleted = 0;

  for (const sourceId of sourceIds) {
    try {
      await deleteSourceApi(sourceId);
      deleted += 1;
    } catch {
      // Continue best-effort bulk operation.
    }
  }

  const skipped = sourceIds.length - deleted;
  return {
    requested: sourceIds.length,
    deleted,
    skipped,
    message:
      skipped === 0
        ? "All selected sources deleted"
        : `${deleted}/${sourceIds.length} source(s) deleted`,
  };
}

export async function bulkActivateSourcesApi(
  sourceIds: string[],
  isActive: boolean,
): Promise<{ message: string }> {
  const updates = sourceIds.map((source_id) => ({
    source_id,
    update: { is_active: isActive },
  }));
  const result = await bulkUpdateSourcesApi({ updates });
  return { message: result.message };
}

export async function createSourceApi(
  body: CTISourceCreate,
): Promise<CTISource> {
  return api.post<CTISource>("/cti/sources", body);
}

export async function updateSourceApi(
  sourceId: string,
  body: CTISourceUpdate,
): Promise<CTISource> {
  return api.patch<CTISource>(`/cti/sources/${sourceId}`, body);
}

export async function deleteSourceApi(
  sourceId: string,
): Promise<{ message: string }> {
  return api.delete<{ message: string }>(`/cti/sources/${sourceId}`);
}

// ── CTI Ingestion (Admin) ────────────────────────────────────

export async function triggerIngestionApi(
  sourceId?: string,
): Promise<IngestTriggerResponse> {
  return api.post<IngestTriggerResponse>("/cti/ingest", {
    source_id: sourceId ?? null,
  });
}

export async function listJobsApi(
  sourceId?: string,
  limit: number = 50,
): Promise<IngestionJob[]> {
  const params = new URLSearchParams();
  params.set("limit", String(limit));
  if (sourceId) params.set("source_id", sourceId);
  const qs = params.toString();
  const response = await api.get<{ items: IngestionJob[] }>(
    `/cti/jobs${qs ? `?${qs}` : ""}`,
  );
  return response.items;
}

export async function deleteJobApi(
  jobId: string,
): Promise<{ message: string }> {
  void jobId;
  return { message: "Ingestion job deletion endpoint is not available in current backend CTI contract." };
}

export async function bulkDeleteJobsApi(
  jobIds: string[],
): Promise<IngestionJobBulkDeleteResponse> {
  return {
    requested: jobIds.length,
    deleted: 0,
    skipped: jobIds.length,
    message: "Bulk ingestion job deletion endpoint is not available in current backend CTI contract.",
  };
}

// ── CTI Articles ─────────────────────────────────────────────

export async function listArticlesApi(
  filters: ArticleFilters = {},
): Promise<PaginatedResponse<ArticleListItem>> {
  const params = new URLSearchParams();
  if (filters.page) params.set("page", String(filters.page));
  if (filters.page_size) params.set("page_size", String(filters.page_size));
  if (filters.source_id) params.set("source_id", filters.source_id);
  if (filters.status) params.set("status", filters.status);
  if (filters.category) params.set("category", filters.category);
  if (filters.search) params.set("search", filters.search);
  if (filters.date_from) params.set("date_from", filters.date_from);
  if (filters.date_to) params.set("date_to", filters.date_to);
  if (filters.severity_label) params.set("severity_label", filters.severity_label);
  if (filters.trust_level) params.set("trust_level", filters.trust_level);
  const qs = params.toString();
  return api.get<PaginatedResponse<ArticleListItem>>(
    `/cti/articles${qs ? `?${qs}` : ""}`,
  );
}

export async function getArticleApi(articleId: string): Promise<ArticleDetail> {
  return api.get<ArticleDetail>(`/cti/articles/${articleId}`);
}

// ── Scoring ──────────────────────────────────────────────────

export async function listScoresApi(
  filters: ScoreFilters = {},
): Promise<PaginatedResponse<ThreatScore>> {
  const params = new URLSearchParams();
  if (filters.page) params.set("page", String(filters.page));
  if (filters.page_size) params.set("page_size", String(filters.page_size));
  if (filters.severity_label)
    params.set("severity_label", filters.severity_label);
  if (filters.user_id) params.set("user_id", filters.user_id);
  const qs = params.toString();
  return api.get<PaginatedResponse<ThreatScore>>(
    `/scoring/scores${qs ? `?${qs}` : ""}`,
  );
}

export async function getScoreDetailApi(
  articleId: string,
  filters: ScoreDetailFilters = {},
): Promise<ThreatScoreWithMatches> {
  const params = new URLSearchParams();
  if (filters.refresh) params.set("refresh", "true");
  if (filters.user_id) params.set("user_id", filters.user_id);
  const qs = params.toString();
  return api.get<ThreatScoreWithMatches>(
    `/scoring/article/${articleId}${qs ? `?${qs}` : ""}`,
  );
}

export async function getScoreBatchApi(
  articleIds: string[],
  filters: ScoreDetailFilters = {},
): Promise<ThreatScoreBatchResponse> {
  const params = new URLSearchParams();
  for (const articleId of articleIds) {
    params.append("article_ids", articleId);
  }
  if (filters.refresh) params.set("refresh", "true");
  if (filters.user_id) params.set("user_id", filters.user_id);
  const qs = params.toString();
  return api.get<ThreatScoreBatchResponse>(`/scoring/batch${qs ? `?${qs}` : ""}`);
}

export async function getScoreExplanationApi(
  articleId: string,
  filters: ScoreDetailFilters = {},
): Promise<ThreatScoreExplanation> {
  const params = new URLSearchParams();
  if (filters.refresh) params.set("refresh", "true");
  if (filters.user_id) params.set("user_id", filters.user_id);
  const qs = params.toString();
  return api.get<ThreatScoreExplanation>(
    `/scoring/explanation/${articleId}${qs ? `?${qs}` : ""}`,
  );
}

export async function getSeverityDistributionApi(
  filters: ScoreRequestScope = {},
): Promise<SeverityDistribution> {
  const params = new URLSearchParams();
  if (filters.user_id) params.set("user_id", filters.user_id);
  const qs = params.toString();
  return api.get<SeverityDistribution>(`/scoring/distribution${qs ? `?${qs}` : ""}`);
}

export async function recalculateScoresApi(
  filters: ScoreRequestScope = {},
): Promise<{ message: string }> {
  const params = new URLSearchParams();
  if (filters.user_id) params.set("user_id", filters.user_id);
  const qs = params.toString();
  return api.post<{ message: string }>(`/scoring/recalculate${qs ? `?${qs}` : ""}`);
}

// ── Remediation ──────────────────────────────────────────────

export async function getRemediationApi(
  articleId: string,
): Promise<Remediation> {
  return api.get<Remediation>(`/remediations/${articleId}`);
}

export async function generateRemediationApi(
  articleId: string,
): Promise<Remediation> {
  return api.post<Remediation>(`/remediations/${articleId}/generate`);
}

export async function regenerateRemediationApi(
  articleId: string,
  options?: { max_tokens?: number; temperature?: number },
): Promise<Remediation> {
  return api.post<Remediation>(
    `/remediations/${articleId}/regenerate`,
    options ?? {},
  );
}

export async function updateRemediationApi(
  articleId: string,
  body: RemediationUpdate,
): Promise<Remediation> {
  return api.patch<Remediation>(`/remediations/${articleId}`, body);
}

export async function listRemediationsApi(
  filters: RemediationFilters = {},
): Promise<PaginatedResponse<RemediationListItem>> {
  const params = new URLSearchParams();
  if (filters.page) params.set("page", String(filters.page));
  if (filters.page_size) params.set("page_size", String(filters.page_size));
  if (filters.search) params.set("search", filters.search);
  if (filters.needs_review !== undefined) {
    params.set("needs_review", String(filters.needs_review));
  }
  const qs = params.toString();
  return api.get<PaginatedResponse<RemediationListItem>>(
    `/remediations${qs ? `?${qs}` : ""}`,
  );
}

export async function getArticleSummaryApi(
  articleId: string,
): Promise<ArticleSummary> {
  return api.get<ArticleSummary>(`/cti/articles/${articleId}/summary`);
}

export async function generateArticleSummaryApi(
  articleId: string,
  force: boolean = false,
): Promise<{ message: string }> {
  const suffix = force ? "?force=true" : "";
  return api.post<{ message: string }>(
    `/cti/articles/${articleId}/summary/generate${suffix}`,
  );
}
