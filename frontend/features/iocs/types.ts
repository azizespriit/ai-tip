// ── Core IOC types ──────────────────────────────────────────

export type IOCType =
  | "ipv4"
  | "ipv6"
  | "domain"
  | "url"
  | "md5"
  | "sha1"
  | "sha256"
  | "cve"
  | "email"
  | "filename";

export interface IOCItem {
  id: string;
  article_id: string;
  ioc_type: IOCType;
  value: string;
  context: string | null;
  extraction_method: string;
  is_whitelisted: boolean;
  confidence: number | null;
  first_seen_at: string;
  last_seen_at: string;
}

export interface ThreatEntity {
  id: string;
  article_id: string;
  entity_type: string;
  value: string;
  confidence: number;
  extraction_model: string;
  model_version: string;
}

export type IOCSortField =
  | "last_seen_at"
  | "first_seen_at"
  | "confidence"
  | "ioc_type"
  | "value";

export type SortDirection = "asc" | "desc";

// ── Filter types ────────────────────────────────────────────

export interface IOCFilters {
  page?: number;
  page_size?: number;
  ioc_type?: string;
  value_search?: string;
  article_id?: string;
  source_id?: string;
  first_seen_from?: string;
  first_seen_to?: string;
  min_confidence?: number;
  max_confidence?: number;
  malicious_only?: boolean;
  include_whitelisted?: boolean;
  sort_by?: IOCSortField;
  sort_order?: SortDirection;
}

export interface EntityFilters {
  page?: number;
  page_size?: number;
  entity_type?: string;
  article_id?: string;
}

// ── Pagination ──────────────────────────────────────────────

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface IOCStats {
  total: number;
  by_type: Record<string, number>;
}

// ── IOC type metadata ───────────────────────────────────────

export type IOCTypeCategory = "network" | "hash" | "vulnerability" | "other";

export interface IOCTypeConfig {
  label: string;
  category: IOCTypeCategory;
  color: string;
  bgColor: string;
  borderColor: string;
}

export const IOC_TYPES: IOCType[] = [
  "ipv4",
  "ipv6",
  "domain",
  "url",
  "md5",
  "sha1",
  "sha256",
  "cve",
  "email",
  "filename",
];

export const IOC_TYPE_CONFIG: Record<IOCType, IOCTypeConfig> = {
  ipv4: {
    label: "IPv4",
    category: "network",
    color: "text-blue-400",
    bgColor: "bg-blue-500/10",
    borderColor: "border-blue-500/30",
  },
  ipv6: {
    label: "IPv6",
    category: "network",
    color: "text-blue-400",
    bgColor: "bg-blue-500/10",
    borderColor: "border-blue-500/30",
  },
  domain: {
    label: "Domain",
    category: "network",
    color: "text-purple-400",
    bgColor: "bg-purple-500/10",
    borderColor: "border-purple-500/30",
  },
  url: {
    label: "URL",
    category: "network",
    color: "text-violet-400",
    bgColor: "bg-violet-500/10",
    borderColor: "border-violet-500/30",
  },
  md5: {
    label: "MD5",
    category: "hash",
    color: "text-amber-400",
    bgColor: "bg-amber-500/10",
    borderColor: "border-amber-500/30",
  },
  sha1: {
    label: "SHA1",
    category: "hash",
    color: "text-amber-400",
    bgColor: "bg-amber-500/10",
    borderColor: "border-amber-500/30",
  },
  sha256: {
    label: "SHA256",
    category: "hash",
    color: "text-amber-400",
    bgColor: "bg-amber-500/10",
    borderColor: "border-amber-500/30",
  },
  cve: {
    label: "CVE",
    category: "vulnerability",
    color: "text-red-400",
    bgColor: "bg-red-500/10",
    borderColor: "border-red-500/30",
  },
  email: {
    label: "Email",
    category: "other",
    color: "text-emerald-400",
    bgColor: "bg-emerald-500/10",
    borderColor: "border-emerald-500/30",
  },
  filename: {
    label: "File",
    category: "other",
    color: "text-slate-400",
    bgColor: "bg-slate-500/10",
    borderColor: "border-slate-500/30",
  },
};

// ── Confidence helpers ──────────────────────────────────────

export type ConfidenceLevel =
  | "critical"
  | "high"
  | "medium"
  | "low"
  | "unknown";

export function getConfidenceLevel(confidence: number | null): ConfidenceLevel {
  if (confidence == null) return "unknown";
  if (confidence >= 0.9) return "critical";
  if (confidence >= 0.7) return "high";
  if (confidence >= 0.4) return "medium";
  return "low";
}

export const CONFIDENCE_CONFIG: Record<
  ConfidenceLevel,
  { label: string; color: string; bgColor: string; borderColor: string }
> = {
  critical: {
    label: "Critical",
    color: "text-red-400",
    bgColor: "bg-red-500/10",
    borderColor: "border-red-500/30",
  },
  high: {
    label: "High",
    color: "text-orange-400",
    bgColor: "bg-orange-500/10",
    borderColor: "border-orange-500/30",
  },
  medium: {
    label: "Medium",
    color: "text-yellow-400",
    bgColor: "bg-yellow-500/10",
    borderColor: "border-yellow-500/30",
  },
  low: {
    label: "Low",
    color: "text-emerald-400",
    bgColor: "bg-emerald-500/10",
    borderColor: "border-emerald-500/30",
  },
  unknown: {
    label: "Unknown",
    color: "text-muted-foreground",
    bgColor: "bg-muted/50",
    borderColor: "border-border",
  },
};
