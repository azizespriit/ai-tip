import { api } from "@/lib/api-client";
import type { BuilderSessionResponse, FinalizeResponse } from "./types";

export async function createBuilderSessionApi(): Promise<BuilderSessionResponse> {
  return api.post<BuilderSessionResponse>("/document-builder/sessions");
}

export async function getBuilderSessionApi(
  id: string,
): Promise<BuilderSessionResponse> {
  return api.get<BuilderSessionResponse>(`/document-builder/sessions/${id}`);
}

export async function submitAnswerApi(
  id: string,
  answer: any,
): Promise<BuilderSessionResponse> {
  return api.post<BuilderSessionResponse>(
    `/document-builder/sessions/${id}/answers`,
    { answer },
  );
}

export async function goBackApi(
  id: string,
): Promise<BuilderSessionResponse> {
  return api.post<BuilderSessionResponse>(
    `/document-builder/sessions/${id}/back`,
  );
}

export async function finalizeApi(
  id: string,
): Promise<FinalizeResponse> {
  return api.post<FinalizeResponse>(
    `/document-builder/sessions/${id}/finalize`,
  );
}

export async function getPreviewApi(
  id: string,
): Promise<{ rendered_text: string }> {
  return api.get<{ rendered_text: string }>(
    `/document-builder/sessions/${id}/preview`,
  );
}

export async function deleteBuilderSessionApi(id: string): Promise<void> {
  await api.delete<{ ok: true }>(`/document-builder/sessions/${id}`);
}
