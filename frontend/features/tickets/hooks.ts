import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { createTicketApi, listTicketsApi, updateTicketStatusApi } from "./api";
import type { TicketCreate, TicketFilters, TicketUpdateStatus } from "./types";

export function useTickets(filters: TicketFilters = {}) {
  return useQuery({
    queryKey: ["tickets", filters],
    queryFn: () => listTicketsApi(filters),
    placeholderData: (prev) => prev,
    retry: false,
  });
}

export function useCreateTicket() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: TicketCreate) => createTicketApi(body),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["tickets"] }),
  });
}

export function useUpdateTicketStatus(ticketId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: TicketUpdateStatus) =>
      updateTicketStatusApi(ticketId, body),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["tickets"] }),
  });
}
