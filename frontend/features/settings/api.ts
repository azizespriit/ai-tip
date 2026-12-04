import { api } from "@/lib/api-client";

import type {
  IntegrationConfigCreate,
  IntegrationConfigResponse,
} from "./types";

export async function listIntegrationsApi(): Promise<
  IntegrationConfigResponse[]
> {
  return api.get("/settings/integrations");
}

export async function createIntegrationApi(
  body: IntegrationConfigCreate,
): Promise<IntegrationConfigResponse> {
  return api.post("/settings/integrations", body);
}
