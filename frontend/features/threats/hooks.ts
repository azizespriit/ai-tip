import {
  useQuery,
  useMutation,
  useQueryClient,
  keepPreviousData,
} from "@tanstack/react-query";
import {
  getArticleApi,
  getScoreBatchApi,
  getScoreDetailApi,
  getScoreExplanationApi,
  getSeverityDistributionApi,
  listArticlesApi,
  listScoresApi,
  getRemediationApi,
  generateRemediationApi,
  regenerateRemediationApi,
  listRemediationsApi,
  getArticleSummaryApi,
  generateArticleSummaryApi,
  listSourcesApi,
  createSourceApi,
  updateSourceApi,
  deleteSourceApi,
  bulkUpdateSourcesApi,
  bulkDeleteSourcesApi,
  bulkActivateSourcesApi,
  triggerIngestionApi,
  listJobsApi,
  deleteJobApi,
  bulkDeleteJobsApi,
  recalculateScoresApi,
  updateRemediationApi,
} from "./api";
import type {
  ArticleFilters,
  CTISourceCreate,
  CTISourceFilters,
  CTISourceUpdate,
  CTISourceBulkUpdateRequest,
  RemediationFilters,
  RemediationUpdate,
  ScoreDetailFilters,
  ScoreRequestScope,
  ScoreFilters,
} from "./types";

const ARTICLES_KEY = ["cti", "articles"] as const;
const SCORES_KEY = ["scoring", "scores"] as const;
const SOURCES_KEY = ["cti", "sources"] as const;
const JOBS_KEY = ["cti", "jobs"] as const;
const REMEDIATIONS_KEY = ["remediations"] as const;

export function useArticles(filters: ArticleFilters = {}) {
  return useQuery({
    queryKey: [...ARTICLES_KEY, filters],
    queryFn: () => listArticlesApi(filters),
    placeholderData: keepPreviousData,
  });
}

export function useArticleDetail(articleId: string) {
  return useQuery({
    queryKey: [...ARTICLES_KEY, articleId],
    queryFn: () => getArticleApi(articleId),
    enabled: !!articleId,
  });
}

export function useScores(filters: ScoreFilters = {}) {
  return useQuery({
    queryKey: [...SCORES_KEY, filters],
    queryFn: () => listScoresApi(filters),
    placeholderData: keepPreviousData,
  });
}

export function useScoreDetail(
  articleId: string,
  filters: ScoreDetailFilters = {},
) {
  return useQuery({
    queryKey: [...SCORES_KEY, "detail", articleId, filters],
    queryFn: () => getScoreDetailApi(articleId, filters),
    enabled: !!articleId,
  });
}

export function useScoreBatch(
  articleIds: string[],
  filters: ScoreDetailFilters = {},
) {
  return useQuery({
    queryKey: [...SCORES_KEY, "batch", articleIds, filters],
    queryFn: () => getScoreBatchApi(articleIds, filters),
    enabled: articleIds.length > 0,
    placeholderData: keepPreviousData,
  });
}

export function useScoreExplanation(
  articleId: string,
  filters: ScoreDetailFilters = {},
) {
  return useQuery({
    queryKey: [...SCORES_KEY, "explanation", articleId, filters],
    queryFn: () => getScoreExplanationApi(articleId, filters),
    enabled: !!articleId,
  });
}

export function useRefreshScoreDetail(articleId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => getScoreDetailApi(articleId, { refresh: true }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: [...SCORES_KEY, "detail", articleId] });
      qc.invalidateQueries({ queryKey: [...SCORES_KEY, "explanation", articleId] });
      qc.invalidateQueries({ queryKey: [...SCORES_KEY, "batch"] });
      qc.invalidateQueries({ queryKey: [...SCORES_KEY, "distribution"] });
      qc.invalidateQueries({ queryKey: [...SCORES_KEY] });
    },
  });
}

export function useSeverityDistribution(filters: ScoreRequestScope = {}) {
  return useQuery({
    queryKey: [...SCORES_KEY, "distribution", filters],
    queryFn: () => getSeverityDistributionApi(filters),
  });
}

export function useRemediation(articleId: string) {
  return useQuery({
    queryKey: ["remediation", articleId],
    queryFn: () => getRemediationApi(articleId),
    enabled: !!articleId,
    retry: false,
  });
}

export function useRemediations(filters: RemediationFilters = {}) {
  return useQuery({
    queryKey: [...REMEDIATIONS_KEY, filters],
    queryFn: () => listRemediationsApi(filters),
    placeholderData: keepPreviousData,
  });
}

export function useArticleSummary(articleId: string) {
  return useQuery({
    queryKey: ["article-summary", articleId],
    queryFn: () => getArticleSummaryApi(articleId),
    enabled: !!articleId,
    retry: false,
  });
}

export function useGenerateArticleSummary(articleId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ force = true }: { force?: boolean } = {}) =>
      generateArticleSummaryApi(articleId, force),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["article-summary", articleId] }),
  });
}

// ── CTI Sources (Admin) ──────────────────────────────────────

export function useSources(filters: CTISourceFilters = {}) {
  return useQuery({
    queryKey: [...SOURCES_KEY, filters],
    queryFn: () => listSourcesApi(filters),
    retry: false,
  });
}

export function useCreateSource() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: CTISourceCreate) => createSourceApi(body),
    onSuccess: () => qc.invalidateQueries({ queryKey: SOURCES_KEY }),
  });
}

export function useUpdateSource() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      sourceId,
      body,
    }: {
      sourceId: string;
      body: CTISourceUpdate;
    }) => updateSourceApi(sourceId, body),
    onSuccess: () => qc.invalidateQueries({ queryKey: SOURCES_KEY }),
  });
}

export function useDeleteSource() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (sourceId: string) => deleteSourceApi(sourceId),
    onSuccess: () => qc.invalidateQueries({ queryKey: SOURCES_KEY }),
  });
}

export function useBulkUpdateSources() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (request: CTISourceBulkUpdateRequest) =>
      bulkUpdateSourcesApi(request),
    onSuccess: () => qc.invalidateQueries({ queryKey: SOURCES_KEY }),
  });
}

export function useBulkDeleteSources() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (sourceIds: string[]) => bulkDeleteSourcesApi(sourceIds),
    onSuccess: () => qc.invalidateQueries({ queryKey: SOURCES_KEY }),
  });
}

export function useBulkActivateSources() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ sourceIds, isActive }: { sourceIds: string[]; isActive: boolean }) =>
      bulkActivateSourcesApi(sourceIds, isActive),
    onSuccess: () => qc.invalidateQueries({ queryKey: SOURCES_KEY }),
  });
}

// ── Ingestion Jobs (Admin) ───────────────────────────────────

export function useTriggerIngestion() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      sourceId,
    }: { sourceId?: string; jobType?: string } = {}) =>
      triggerIngestionApi(sourceId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: SOURCES_KEY });
      qc.invalidateQueries({ queryKey: JOBS_KEY });
    },
  });
}

export function useJobs(sourceId?: string) {
  return useQuery({
    queryKey: [...JOBS_KEY, sourceId],
    queryFn: () => listJobsApi(sourceId),
    retry: false,
    refetchInterval: 3000,
    refetchIntervalInBackground: true,
  });
}

export function useJobsWithLimit(sourceId?: string, limit: number = 50) {
  return useQuery({
    queryKey: [...JOBS_KEY, sourceId, limit],
    queryFn: () => listJobsApi(sourceId, limit),
    retry: false,
    refetchInterval: 3000,
    refetchIntervalInBackground: true,
  });
}

export function useDeleteJob() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (jobId: string) => deleteJobApi(jobId),
    onSuccess: () => qc.invalidateQueries({ queryKey: JOBS_KEY }),
  });
}

export function useBulkDeleteJobs() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (jobIds: string[]) => bulkDeleteJobsApi(jobIds),
    onSuccess: () => qc.invalidateQueries({ queryKey: JOBS_KEY }),
  });
}

// ── Scoring Recalculate (Admin) ──────────────────────────────

export function useRecalculateScores() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (filters: ScoreRequestScope = {}) => recalculateScoresApi(filters),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: SCORES_KEY });
    },
  });
}

// ── Remediation Update ───────────────────────────────────────

export function useUpdateRemediation(articleId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: RemediationUpdate) =>
      updateRemediationApi(articleId, body),
    onSuccess: () =>
      qc.invalidateQueries({ queryKey: ["remediation", articleId] }),
  });
}

export function useGenerateRemediation(articleId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => generateRemediationApi(articleId),
    onSuccess: () =>
      qc.invalidateQueries({ queryKey: ["remediation", articleId] }),
  });
}

export function useRegenerateRemediation(articleId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (options?: { max_tokens?: number; temperature?: number }) =>
      regenerateRemediationApi(articleId, options),
    onSuccess: () =>
      qc.invalidateQueries({ queryKey: ["remediation", articleId] }),
  });
}
