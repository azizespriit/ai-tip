"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  createBuilderSessionApi,
  getBuilderSessionApi,
  submitAnswerApi,
  goBackApi,
  finalizeApi,
  deleteBuilderSessionApi,
} from "./api";

const SESSION_KEY = ["document-builder", "session"] as const;

export function useBuilderSession(id: string | null) {
  return useQuery({
    queryKey: [...SESSION_KEY, id],
    queryFn: () => getBuilderSessionApi(id!),
    enabled: !!id,
  });
}

export function useCreateBuilderSession() {
  return useMutation({
    mutationFn: () => createBuilderSessionApi(),
  });
}

export function useSubmitAnswer(sessionId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (answer: any) => submitAnswerApi(sessionId, answer),
    onSuccess: () =>
      qc.invalidateQueries({ queryKey: [...SESSION_KEY, sessionId] }),
  });
}

export function useGoBack(sessionId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => goBackApi(sessionId),
    onSuccess: () =>
      qc.invalidateQueries({ queryKey: [...SESSION_KEY, sessionId] }),
  });
}

export function useFinalize(sessionId: string) {
  return useMutation({
    mutationFn: () => finalizeApi(sessionId),
  });
}

export function useDeleteBuilderSession() {
  return useMutation({
    mutationFn: (id: string) => deleteBuilderSessionApi(id),
  });
}
