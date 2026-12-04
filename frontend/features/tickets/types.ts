export type SeverityLabel = "low" | "medium" | "high" | "critical";

export type TicketStatus =
  | "open"
  | "in_progress"
  | "review"
  | "resolved"
  | "closed"
  | "pending_sync";

export interface TicketResponse {
  id: string;
  article_id: string;
  user_id: string;
  provider: string;
  external_id: string | null;
  external_url: string | null;
  title: string;
  description: string | null;
  severity_label: SeverityLabel;
  status: TicketStatus;
  auto_created: boolean;
  due_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface TicketCreate {
  article_id: string;
  title: string;
  description?: string;
  severity_label: SeverityLabel;
}

export interface TicketUpdateStatus {
  status: TicketStatus;
}

export interface TicketFilters {
  page?: number;
  page_size?: number;
  status?: TicketStatus;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}
