export interface DashboardStats {
  total_articles: number;
  total_iocs: number;
  total_tickets: number;
  critical_threats: number;
  high_threats: number;
  medium_threats: number;
  low_threats: number;
  articles_last_24h: number;
}

export interface SeverityDistribution {
  critical: number;
  high: number;
  medium: number;
  low: number;
}

export interface ArticleStatusBreakdown {
  raw: number;
  cleaned: number;
  enriched: number;
  cve_enriched: number;
  embedded: number;
  failed: number;
}

export interface PipelineHealth {
  article_statuses: ArticleStatusBreakdown;
  jobs_pending: number;
  jobs_running: number;
  jobs_completed_24h: number;
  jobs_failed_24h: number;
  last_ingestion_at: string | null;
}
