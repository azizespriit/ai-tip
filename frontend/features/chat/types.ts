// Chat feature types aligned with backend /api/v1/chat contracts.

export interface PaginationMeta {
  total: number;
  page: number;
  per_page: number;
  pages: number;
}

export interface ChatSession {
  id: string;
  title: string | null;
  message_count: number;
  last_message_preview: string | null;
  document_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface ChatSource {
  chunk_idx: number | null;
  section: string | null;
  page: number | null;
  document_id: string | null;
  zone: string | null;
  zone_type: string | null;
  asset: string | null;
  asset_type: string | null;
  criticality: string | null;
  services_summary: string | null;
  score: number;
  qdrant_score?: number;
  retrieval_score?: number | null;
  lexical_score?: number | null;
  fusion_score?: number | null;
  rerank_score?: number | null;
}

export interface ChatMessage {
  id: string;
  session_id: string;
  role: "user" | "assistant" | "system";
  status: "pending" | "in_progress" | "completed" | "failed";
  content: string;
  sources_json: ChatSource[] | null;
  token_count: number | null;
  run_id: string | null;
  failure_code: string | null;
  refusal_code: string | null;
  reasoning_mode: string | null;
  latency_ms: number | null;
  created_at: string;
}

export interface ChatMessageList {
  items: ChatMessage[];
  meta: PaginationMeta;
}

export interface ChatHealthResponse {
  status: "healthy" | "unhealthy";
  checks: Record<string, "healthy" | "unhealthy">;
}

export interface ChatTelemetryResponse {
  metrics: Record<string, number>;
}

/** SSE event payloads */
export interface SSEStartEvent {
  run_id: string;
}

export interface SSEStatusEvent {
  stage: string;
  detail?: string;
}

export interface SSETokenEvent {
  token: string;
}

export interface SSESourcesEvent {
  sources: ChatSource[];
}

export interface SSEDoneEvent {
  processing_time_ms: number;
  tokens_used: number;
}

export interface SSEErrorEvent {
  error_code: string;
  detail: string;
}

export interface SSERefusalEvent {
  refusal_code: string;
  detail: string;
}

export interface SSEMetadataEvent {
  reasoning_mode: string;
}
