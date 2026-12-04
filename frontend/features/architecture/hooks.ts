"use client";

import { useEffect } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  deleteArchitectureApi,
  getArchitectureStatusApi,
  getArchitectureTemplateApi,
  getMyArchitectureApi,
  getTrackedArchitectureDocumentId,
  retryArchitectureApi,
  uploadArchitectureApi,
} from "./api";
import { TERMINAL_STATUSES, type DocumentStatus } from "./types";

export const ARCHITECTURE_QUERY_KEY = ["architecture", "me"] as const;

export function useMyArchitecture(options?: { enabled?: boolean }) {
  const trackedDocumentId = getTrackedArchitectureDocumentId();
  const enabled = (options?.enabled ?? true) && !!trackedDocumentId;

  return useQuery({
    queryKey: [...ARCHITECTURE_QUERY_KEY, trackedDocumentId],
    queryFn: getMyArchitectureApi,
    enabled,
    retry: false,
    refetchOnMount: false,
    refetchOnReconnect: false,
    refetchOnWindowFocus: false,
  });
}

export function useArchitectureStatus(
  documentId: string | null,
  currentStatus?: DocumentStatus,
) {
  const queryClient = useQueryClient();

  const query = useQuery({
    queryKey: ["architecture", "status", documentId],
    queryFn: () => getArchitectureStatusApi(documentId!),
    enabled:
      !!documentId &&
      (!currentStatus || !TERMINAL_STATUSES.includes(currentStatus)),
    refetchInterval: (q) => {
      const status = q.state.data?.status;
      if (!status || TERMINAL_STATUSES.includes(status)) return false;
      return 3_000;
    },
    refetchIntervalInBackground: false,
  });

  // When polling detects a terminal status, trigger a single refresh of the
  // architecture data. This replaces the previous select() side-effect which
  // was causing invalidateQueries to fire on every render cycle, producing an
  // infinite refetch loop.
  useEffect(() => {
    if (query.data && TERMINAL_STATUSES.includes(query.data.status)) {
      queryClient.invalidateQueries({ queryKey: ARCHITECTURE_QUERY_KEY });
    }
  }, [query.data, queryClient]);

  return query;
}

export function useUploadArchitecture() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (file: File) => uploadArchitectureApi(file),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ARCHITECTURE_QUERY_KEY });
    },
  });
}

export function useRetryArchitecture() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (documentId: string) => retryArchitectureApi(documentId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ARCHITECTURE_QUERY_KEY });
    },
  });
}

export function useArchitectureTemplate(enabled: boolean = true) {
  return useQuery({
    queryKey: ["architecture", "template"],
    queryFn: getArchitectureTemplateApi,
    enabled,
    staleTime: 1000 * 60 * 15,
    retry: false,
  });
}

export function useDeleteArchitecture() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (documentId?: string) => deleteArchitectureApi(documentId),
    onSuccess: () => {
      queryClient.removeQueries({ queryKey: ARCHITECTURE_QUERY_KEY });
    },
  });
}

export function useCancelUpload() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (documentId: string) => deleteArchitectureApi(documentId),
    onSuccess: () => {
      queryClient.removeQueries({ queryKey: ARCHITECTURE_QUERY_KEY });
    },
  });
}
