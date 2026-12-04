export type AlertSource = {
  count: number;
  source: string;
};

export type AlertEntry = {
  sources: AlertSource[];
  count: number;
  user: string;
};

export type ExecPayload = {
  alerts: AlertEntry[];
  triggered_time: string;
  watch_id: string;
  threshold: number;
  window: string;
};

export type ParsedIOC = {
  data: string;
  data_type: string;
  is_private_ip?: boolean;
};

export type AbuseIPDBTaxonomy = {
  level: string;
  namespace: string;
  predicate: string;
  value: unknown;
};

export type AbuseIPDBData = {
  ipAddress?: string;
  isPublic?: boolean;
  ipVersion?: number;
  abuseConfidenceScore?: number;
  countryCode?: string | null;
  countryName?: string | null;
  usageType?: string;
  isp?: string | null;
  domain?: string | null;
  isTor?: boolean;
  totalReports?: number;
  numDistinctUsers?: number;
  lastReportedAt?: string | null;
};

export type ElasticAlert = {
  timestamp?: string;
  rule_id?: string;
  severity?: string;
  description?: string;
  attacker_ip?: string;
  target_ip?: string;
  request_url?: string;
  mitre_technique?: string;
  [key: string]: unknown;
};

export type IrisCaseData = {
  case_name?: string;
  case_description?: string;
  case_soc_id?: string;
  case_id?: number;
  severity_id?: number;
  open_date?: string;
  case_uuid?: string;
};

export type ShufflePayload = {
  $exec?: ExecPayload;
  $change_me?: unknown;
  $http_1?: unknown;
  $disable_user_?: {
    status: number;
    body?: {
      status?: string;
      data?: string;
      dataType?: string;
      analyzerName?: string;
      report?: {
        summary?: { taxonomies?: AbuseIPDBTaxonomy[] };
        full?: { values?: { data?: AbuseIPDBData }[] };
      };
    };
  };
  $shuffle_tools_1?: {
    success?: string;
    output?: string;
    error_logs?: string;
  }[];
  $iris_v2_1?: {
    status: number;
    body?: {
      status?: string;
      message?: string;
      data?: IrisCaseData;
    };
  };
  alert?: ElasticAlert;
  // Endpoint / malware scan shape
  ip_addresses?: string[];
  malware_signature?: string;
};

export type ShuffleEvent = {
  id: string | number;
  received_at: string;
  payload: ShufflePayload;
  // scalar columns surfaced by the backend (from history endpoint)
  watch_id?: string | null;
  triggered_time?: string | null;
  alert_count?: number | null;
  threshold?: number | null;
  window?: string | null;
};
