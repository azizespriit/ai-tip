import { api } from "@/lib/api-client";

import type {
  PaginatedResponse,
  TicketCreate,
  TicketFilters,
  TicketResponse,
  TicketUpdateStatus,
} from "./types";

export async function listTicketsApi(
  filters: TicketFilters = {},
): Promise<PaginatedResponse<TicketResponse>> {
  const params = new URLSearchParams();
  if (filters.page) params.set("page", String(filters.page));
  if (filters.page_size) params.set("page_size", String(filters.page_size));
  if (filters.status) params.set("status", filters.status);
  const qs = params.toString();
  return api.get(`/tickets${qs ? `?${qs}` : ""}`);
}

export async function createTicketApi(
  body: TicketCreate,
): Promise<TicketResponse> {
  return api.post("/tickets", body);
}

export async function getTicketApi(id: string): Promise<TicketResponse> {
  return api.get(`/tickets/${id}`);
}

export async function updateTicketStatusApi(
  id: string,
  body: TicketUpdateStatus,
): Promise<TicketResponse> {
  return api.patch(`/tickets/${id}/status`, body);
}
