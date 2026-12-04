"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  createSessionApi,
  deleteSessionApi,
  getChatHealthApi,
  getChatTelemetryApi,
  listMessagesApi,
  listSessionsApi,
} from "./api";

export const CHAT_SESSIONS_KEY = ["chat", "sessions"] as const;
export const CHAT_HEALTH_KEY = ["chat", "health"] as const;
export const CHAT_TELEMETRY_KEY = ["chat", "telemetry"] as const;

export function useChatSessions() {
  return useQuery({
    queryKey: [...CHAT_SESSIONS_KEY],
    queryFn: listSessionsApi,
  });
}

export function useChatSessionMessages(sessionId: string | null) {
  return useQuery({
    queryKey: ["chat", "session", sessionId, "messages"],
    queryFn: () => listMessagesApi(sessionId!),
    enabled: !!sessionId,
  });
}

export function useCreateChatSession() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (title?: string) => createSessionApi(title),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [...CHAT_SESSIONS_KEY] });
    },
  });
}

export function useDeleteChatSession() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (sessionId: string) => deleteSessionApi(sessionId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [...CHAT_SESSIONS_KEY] });
    },
  });
}

export function useChatHealth() {
  return useQuery({
    queryKey: [...CHAT_HEALTH_KEY],
    queryFn: getChatHealthApi,
    refetchInterval: 30_000,
    refetchIntervalInBackground: true,
  });
}

export function useChatTelemetry(enabled: boolean = true) {
  return useQuery({
    queryKey: [...CHAT_TELEMETRY_KEY],
    queryFn: getChatTelemetryApi,
    enabled,
    refetchInterval: 15_000,
    refetchIntervalInBackground: true,
  });
}
