import { api } from "@/lib/api-client";
import type {
  ChatHealthResponse,
  ChatMessage,
  ChatMessageList,
  ChatSession,
  ChatSource,
  ChatTelemetryResponse,
  SSEDoneEvent,
  SSEErrorEvent,
  SSEMetadataEvent,
  SSERefusalEvent,
  SSESourcesEvent,
  SSEStartEvent,
  SSEStatusEvent,
  SSETokenEvent,
} from "./types";

type BackendPageMeta = {
  total: number;
  page: number;
  per_page: number;
  pages: number;
};

type BackendSession = {
  session_id: string;
  title: string | null;
  message_count: number;
  document_id: string | null;
  created_at: string;
  updated_at: string;
};

type BackendSessionListResponse = {
  items: BackendSession[];
  meta: BackendPageMeta;
};

type BackendSource = {
  chunk_index: number;
  section: string | null;
  page: number | null;
  document_id: string | null;
  retrieval_score: number | null;
  lexical_score: number | null;
  fusion_score: number | null;
  rerank_score: number | null;
};

type BackendMessage = {
  message_id: string;
  role: "user" | "assistant";
  status: "pending" | "in_progress" | "completed" | "failed";
  content: string;
  sources: BackendSource[];
  run_id: string | null;
  failure_code: string | null;
  latency_ms: number | null;
  created_at: string;
};

type BackendMessageListResponse = {
  items: BackendMessage[];
  meta: BackendPageMeta;
};

function asNumber(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) return value;
  return null;
}

function toChatSession(session: BackendSession): ChatSession {
  return {
    id: session.session_id,
    title: session.title,
    message_count: session.message_count,
    last_message_preview: null,
    document_id: session.document_id ?? null,
    created_at: session.created_at,
    updated_at: session.updated_at,
  };
}

function toNormalizedScore(source: BackendSource): number {
  const candidate =
    source.rerank_score ??
    source.fusion_score ??
    source.retrieval_score ??
    source.lexical_score ??
    0;
  if (!Number.isFinite(candidate)) return 0;
  return Math.max(0, Math.min(1, candidate));
}

function toChatSource(source: BackendSource): ChatSource {
  return {
    chunk_idx: source.chunk_index ?? null,
    section: source.section ?? null,
    page: source.page ?? null,
    document_id: source.document_id ?? null,
    zone: null,
    zone_type: null,
    asset: null,
    asset_type: null,
    criticality: null,
    services_summary: null,
    score: toNormalizedScore(source),
    qdrant_score: source.retrieval_score ?? undefined,
    retrieval_score: source.retrieval_score,
    lexical_score: source.lexical_score,
    fusion_score: source.fusion_score,
    rerank_score: source.rerank_score,
  };
}

function toChatSourceFromUnknown(value: unknown): ChatSource | null {
  if (!value || typeof value !== "object") return null;
  const src = value as Record<string, unknown>;
  return toChatSource({
    chunk_index: asNumber(src.chunk_index) ?? asNumber(src.chunk_idx) ?? 0,
    section: typeof src.section === "string" ? src.section : null,
    page: asNumber(src.page),
    retrieval_score: asNumber(src.retrieval_score),
    lexical_score: asNumber(src.lexical_score),
    fusion_score: asNumber(src.fusion_score),
    rerank_score: asNumber(src.rerank_score),
  });
}

function toChatMessage(
  message: BackendMessage,
  sessionId: string,
): ChatMessage {
  return {
    id: message.message_id,
    session_id: sessionId,
    role: message.role,
    status: message.status,
    content: message.content,
    sources_json:
      message.sources.length > 0 ? message.sources.map(toChatSource) : null,
    token_count: null,
    run_id: message.run_id,
    failure_code: message.failure_code,
    refusal_code: null,
    reasoning_mode: null,
    latency_ms: message.latency_ms,
    created_at: message.created_at,
  };
}

export async function createSessionApi(
  title?: string | null,
): Promise<ChatSession> {
  const response = await api.post<BackendSession>("/chat/sessions", { title });
  return toChatSession(response);
}

export async function listSessionsApi(): Promise<ChatSession[]> {
  const response = await api.get<BackendSessionListResponse>(
    "/chat/sessions?page=1&per_page=100",
  );
  return response.items.map(toChatSession);
}

export async function listMessagesApi(
  sessionId: string,
): Promise<ChatMessageList> {
  const response = await api.get<BackendMessageListResponse>(
    `/chat/sessions/${sessionId}/messages?page=1&per_page=100`,
  );
  return {
    items: response.items.map((item) => toChatMessage(item, sessionId)),
    meta: response.meta,
  };
}

export async function deleteSessionApi(
  sessionId: string,
): Promise<{ message: string }> {
  return api.delete<{ message: string }>(`/chat/sessions/${sessionId}`);
}

export async function getChatHealthApi(): Promise<ChatHealthResponse> {
  return api.get<ChatHealthResponse>("/chat/health");
}

export async function getChatTelemetryApi(): Promise<ChatTelemetryResponse> {
  return api.get<ChatTelemetryResponse>("/chat/telemetry");
}

/**
 * Open an SSE stream for a message.
 */
export function streamMessage(
  sessionId: string,
  content: string,
  callbacks: {
    onStart?: (data: SSEStartEvent) => void;
    onStatus?: (data: SSEStatusEvent) => void;
    onToken: (token: string) => void;
    onSources: (sources: ChatSource[]) => void;
    onDone: (data: SSEDoneEvent) => void;
    onError: (error: unknown) => void;
    onRefusal?: (data: SSERefusalEvent) => void;
    onMetadata?: (data: SSEMetadataEvent) => void;
  },
): AbortController {
  const controller = new AbortController();

  (async () => {
    try {
      const { getAccessToken } = await import("@/features/auth/token-storage");
      const API_BASE =
        process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

      const token = getAccessToken();
      const idempotencyKey =
        typeof crypto !== "undefined" && "randomUUID" in crypto
          ? crypto.randomUUID()
          : `chat-${Date.now()}`;

      const response = await fetch(
        `${API_BASE}/chat/sessions/${sessionId}/messages`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Accept: "text/event-stream",
            "X-Idempotency-Key": idempotencyKey,
            ...(token ? { Authorization: `Bearer ${token}` } : {}),
          },
          credentials: "include",
          body: JSON.stringify({ content, idempotency_key: idempotencyKey }),
          signal: controller.signal,
        },
      );

      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        callbacks.onError(
          new Error(
            (body as Record<string, string>)?.detail ??
              (body as Record<string, string>)?.message ??
              `Request failed: ${response.status}`,
          ),
        );
        return;
      }

      const reader = response.body?.getReader();
      if (!reader) {
        callbacks.onError(new Error("No response body"));
        return;
      }

      const decoder = new TextDecoder();
      let buffer = "";
      let currentEvent = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() ?? "";

        for (const line of lines) {
          if (line.startsWith("event: ")) {
            currentEvent = line.slice(7).trim();
            continue;
          }
          if (!line.startsWith("data: ")) continue;
          const raw = line.slice(6);
          try {
            const data = JSON.parse(raw) as
              | SSEStartEvent
              | SSEStatusEvent
              | SSETokenEvent
              | SSESourcesEvent
              | SSEDoneEvent
              | SSEErrorEvent;

            if (currentEvent === "start") {
              callbacks.onStart?.(data as SSEStartEvent);
            } else if (currentEvent === "status") {
              callbacks.onStatus?.(data as SSEStatusEvent);
            } else if (currentEvent === "token") {
              callbacks.onToken((data as SSETokenEvent).token);
            } else if (currentEvent === "sources") {
              const rawSources =
                (data as { sources?: unknown[] }).sources ?? [];
              const sources = rawSources
                .map(toChatSourceFromUnknown)
                .filter((item): item is ChatSource => item !== null);
              callbacks.onSources(sources);
            } else if (currentEvent === "done") {
              callbacks.onDone(data as SSEDoneEvent);
            } else if (currentEvent === "error") {
              const err = data as SSEErrorEvent;
              callbacks.onError(new Error(err.detail || err.error_code));
            } else if (currentEvent === "refusal") {
              callbacks.onRefusal?.(data as SSERefusalEvent);
            } else if (currentEvent === "metadata") {
              callbacks.onMetadata?.(data as SSEMetadataEvent);
            }
          } catch {
            // ignore malformed stream frames
          }
        }
      }
    } catch (err) {
      if ((err as Error).name !== "AbortError") {
        callbacks.onError(err);
      }
    }
  })();

  return controller;
}
