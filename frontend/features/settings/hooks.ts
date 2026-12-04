import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { createIntegrationApi, listIntegrationsApi } from "./api";
import type { IntegrationConfigCreate } from "./types";

export function useIntegrations() {
  return useQuery({
    queryKey: ["integrations"],
    queryFn: listIntegrationsApi,
    retry: false,
  });
}

export function useCreateIntegration() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: IntegrationConfigCreate) => createIntegrationApi(body),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["integrations"] }),
  });
}
