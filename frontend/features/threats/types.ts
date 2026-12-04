// Types mirroring backend schemas: cti.py + scoring.py

export interface CTISource {
  id: string;
  name: string;
  source_type: "rss" | "api" | "manual";
  api_subtype: "kev" | "epss" | null;
  url: string;
  trust_level: "high" | "medium" | "low";
  fetch_interval: number;
  is_active: boolean;
  last_fetched_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface ArticleListItem {
  id: string;
  source_id: string;
  source_name: string | null;
  source_type: string | null;
  source_trust_level: "high" | "medium" | "low" | null;
  title: string;
  url: string;
  published_at: string | null;
  status: string;
  severity_label: SeverityLabel | null;
  risk_score: number | null;
  score_computed_at: string | null;
  ioc_count: number;
  threat_entity_count: number;
  cve_count: number;
  tag_count: number;
  technique_count: number;
  language: string | null;
  word_count: number | null;
  rejection_reason: string | null;
  created_at: string;
  updated_at: string;
}

export interface ArticleTag {
  label: string;
  score: number;
  classification_model: string;
}

export interface AttackTechnique {
  technique_id: string;
  technique_name: string | null;
  matched_keyword: string | null;
}

export interface IOCItem {
  id: string;
  ioc_type: string;
  value: string;
  context: string | null;
  extraction_method: string;
  confidence: number | null;
  first_seen_at: string;
  last_seen_at: string;
}

export interface ThreatEntity {
  id: string;
  entity_type: string;
  value: string;
  confidence: number;
  extraction_model: string;
}

export interface CVEItem {
  id: string;
  cve_id: string;
  description: string | null;
  cvss_base_score: number | null;
  cvss_severity: string | null;
  epss_score: number | null;
  epss_percentile: number | null;
  in_kev: boolean;
  kev_date_added: string | null;
}

export interface ArticleDetail {
  id: string;
  source_id: string;
  title: string;
  url: string;
  cleaned_content: string | null;
  published_at: string | null;
  status: string;
  language: string | null;
  word_count: number | null;
  tags: ArticleTag[];
  attack_techniques: AttackTechnique[];
  iocs: IOCItem[];
  threat_entities: ThreatEntity[];
  cves: CVEItem[];
  created_at: string;
  updated_at: string;
}

// Scoring types
export interface ThreatScore {
  id: string;
  article_id: string;
  user_id: string;
  relevance_score: number;
  risk_score: number;
  severity_label: SeverityLabel;
  score_explanation: string | null;
  score_breakdown: ScoreBreakdown;
  computed_at: string | null;
}

export interface ArchitectureMatch {
  id: string;
  score_id: string;
  asset_id: string | null;
  zone_name: string | null;
  asset_name: string | null;
  match_type: string;
  confidence: number;
  matched_text: string | null;
}

export interface ThreatScoreWithMatches {
  score: ThreatScore;
  matches: ArchitectureMatch[];
}

export interface ScoreComponentDetail {
  points: number;
  max_points: number;
  available: boolean;
  reason: string;
}

export interface ScoreDimensionBreakdown {
  raw_total: number;
  available_max: number;
  normalized: number;
  components: Record<string, ScoreComponentDetail>;
}

export interface ScoreSeverityBreakdown {
  combined_max_score: number;
  label: SeverityLabel;
}

export interface ScoreArchitectureMatchesBreakdown {
  count: number;
  types: string[];
}

export interface ScoreTicketCandidateBreakdown {
  should_create: boolean;
  sla_hours: number | null;
  severity: SeverityLabel;
}

export interface ScoreBreakdown {
  relevance?: ScoreDimensionBreakdown;
  risk?: ScoreDimensionBreakdown;
  severity?: ScoreSeverityBreakdown;
  architecture_matches?: ScoreArchitectureMatchesBreakdown;
  ticket_candidate?: ScoreTicketCandidateBreakdown;
  [key: string]: unknown;
}

export interface ThreatScoreBatchResponse {
  requested: number;
  returned: number;
  missing_article_ids: string[];
  items: ThreatScoreWithMatches[];
}

export interface ThreatScoreExplanation {
  article_id: string;
  user_id: string;
  relevance_score: number;
  risk_score: number;
  severity_label: SeverityLabel;
  computed_at: string | null;
  score_explanation: string | null;
  score_breakdown: ScoreBreakdown;
  architecture_matches: ArchitectureMatch[];
}

export interface SeverityDistribution {
  critical: number;
  high: number;
  medium: number;
  low: number;
}

export type SeverityLabel = "critical" | "high" | "medium" | "low";

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface ArticleFilters {
  page?: number;
  page_size?: number;
  source_id?: string;
  status?: string;
  category?: string;
  search?: string;
  date_from?: string;
  date_to?: string;
  severity_label?: SeverityLabel;
  trust_level?: "high" | "medium" | "low";
}

export interface CTISourceFilters {
  search?: string;
  source_type?: "rss" | "api" | "manual";
  trust_level?: "high" | "medium" | "low";
  is_active?: boolean;
}

export interface ScoreFilters {
  page?: number;
  page_size?: number;
  severity_label?: SeverityLabel;
  user_id?: string;
}

export interface ScoreRequestScope {
  user_id?: string;
}

export interface ScoreDetailFilters extends ScoreRequestScope {
  refresh?: boolean;
}

// Remediation types
export interface RemediationQualityFlag {
  code: string;
  severity: "high" | "medium" | "low";
  detail: string;
}

export interface Remediation {
  id: string;
  article_id: string;
  user_id: string;
  content: string;
  confidence: number | null;
  is_edited: boolean;
  prompt_version: string;
  model_name: string;
  generated_at: string;
  updated_at: string;
  needs_review: boolean;
  grounding_score: number | null;
  quality_flags: RemediationQualityFlag[] | null;
  evidence_payload?: Record<string, unknown> | null;
  evidence_citations?: string[] | null;
}

export interface RemediationUpdate {
  content: string;
}

export interface RemediationListItem {
  id: string;
  article_id: string;
  user_id: string;
  article_title: string;
  article_url: string;
  severity_label: SeverityLabel | null;
  confidence: number | null;
  is_edited: boolean;
  grounding_score: number | null;
  needs_review: boolean;
  generated_at: string;
  updated_at: string;
}

export interface RemediationFilters {
  page?: number;
  page_size?: number;
  needs_review?: boolean;
  search?: string;
}

export interface ArticleSummary {
  article_id: string;
  summary: string;
  model_name: string | null;
  generated_at: string | null;
}

// CTI Source CRUD types
export interface CTISourceCreate {
  name: string;
  source_type: "rss" | "api" | "manual";
  api_subtype?: "kev" | "epss" | null;
  url: string;
  trust_level?: "high" | "medium" | "low";
  fetch_interval?: number;
  is_active?: boolean;
}

export interface CTISourceUpdate {
  name?: string;
  source_type?: "rss" | "api" | "manual";
  api_subtype?: "kev" | "epss" | null;
  url?: string;
  trust_level?: "high" | "medium" | "low";
  fetch_interval?: number;
  is_active?: boolean;
}

export interface IngestTriggerResponse {
  message: string;
  enqueued_sources: number;
  source_ids: string[];
}

// Ingestion Job types
export interface IngestionJob {
  id: string;
  source_id: string | null;
  job_type: string;
  status: string;
  articles_fetched: number;
  articles_processed: number;
  articles_failed: number;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface IngestionJobBulkDeleteResponse {
  requested: number;
  deleted: number;
  skipped: number;
  message: string;
}

// CTI Source bulk-operation types

export interface CTISourceBulkUpdateItem {
  source_id: string;
  update: CTISourceUpdate;
}

export interface CTISourceBulkUpdateRequest {
  updates: CTISourceBulkUpdateItem[];
}

export interface CTISourceBulkUpdateResponse {
  requested: number;
  updated: number;
  failed: number;
  errors: string[];
  message: string;
}

export interface CTISourceBulkDeleteRequest {
  source_ids: string[];
}

export interface CTISourceBulkDeleteResponse {
  requested: number;
  deleted: number;
  skipped: number;
  message: string;
}
