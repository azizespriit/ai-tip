import { ApiClientError, api } from "@/lib/api-client";
import type {
  ArchitectureDocument,
  ArchitectureProfile,
  ArchitectureStatus,
  ArchitectureTemplate,
  AssetInZone,
  BackendDocumentStatus,
  DocumentStatus,
  FullArchitecture,
  ZoneWithAssets,
} from "./types";

const ARCH_DOC_ID_STORAGE_KEY = "architecture_document_id";
const ARCH_DOC_FILENAME_STORAGE_KEY = "architecture_document_filename";

interface BackendUploadResponse {
  document_id: string;
  status: BackendDocumentStatus;
  stage: string;
  progress_percent: number;
}

interface BackendRetryResponse {
  document_id: string;
  status: BackendDocumentStatus;
  stage: string;
  progress_percent: number;
}

interface BackendStatusResponse {
  document_id: string;
  status: BackendDocumentStatus;
  stage: string;
  progress_percent: number;
  profile_available: boolean;
  chunks_embedded: boolean;
  warnings_count: number;
  warning_summary: string | null;
  error_summary: string | null;
  document_class: string | null;
  document_class_confidence: number | null;
  updated_at: string;
  created_at: string;
  file_size_bytes: number;
  mime_type: string;
  original_filename: string;
}

interface CanonicalZonePayload {
  id: string;
  name: string;
  zone_type: string;
  description: string | null;
  evidence?: string[];
}

interface CanonicalAssetPayload {
  id: string;
  zone_id: string;
  name: string;
  asset_type: string;
  vendor: string | null;
  product: string | null;
  version: string | null;
  criticality: string;
  evidence?: string[];
}

interface CanonicalProfilePayload {
  organization_name?: string | null;
  architecture_summary?: string | null;
  technologies?: string[];
  security_controls?: string[];
  network_segmentation_notes?: string | null;
  zones: CanonicalZonePayload[];
  assets: CanonicalAssetPayload[];
  services?: unknown[];
}

interface BackendProfileResponse {
  document_id: string;
  status: BackendDocumentStatus;
  profile: CanonicalProfilePayload;
}

function isBrowser(): boolean {
  return typeof window !== "undefined";
}

function normalizeStatus(status: BackendDocumentStatus): DocumentStatus {
  return status === "completed_partial" ? "partial" : status;
}

function getStoredFilename(): string {
  if (!isBrowser()) return "Architecture document";
  return (
    window.localStorage.getItem(ARCH_DOC_FILENAME_STORAGE_KEY) ??
    "Architecture document"
  );
}

function setStoredFilename(filename: string): void {
  if (!isBrowser()) return;
  window.localStorage.setItem(ARCH_DOC_FILENAME_STORAGE_KEY, filename);
}

function clearStoredFilename(): void {
  if (!isBrowser()) return;
  window.localStorage.removeItem(ARCH_DOC_FILENAME_STORAGE_KEY);
}

function setTrackedArchitectureDocumentId(documentId: string): void {
  if (!isBrowser()) return;
  window.localStorage.setItem(ARCH_DOC_ID_STORAGE_KEY, documentId);
}

export function getTrackedArchitectureDocumentId(): string | null {
  if (!isBrowser()) return null;
  return window.localStorage.getItem(ARCH_DOC_ID_STORAGE_KEY);
}

export function clearTrackedArchitectureDocumentId(): void {
  if (!isBrowser()) return;
  window.localStorage.removeItem(ARCH_DOC_ID_STORAGE_KEY);
  clearStoredFilename();
}

function toArchitectureStatusFromUpload(
  payload: BackendUploadResponse | BackendRetryResponse,
  filename: string
): ArchitectureStatus {
  return {
    id: payload.document_id,
    status: normalizeStatus(payload.status),
    stage: payload.stage,
    progress_percent: payload.progress_percent,
    profile_available: false,
    chunks_embedded: false,
    warning_summary: null,
    warnings_count: 0,
    document_class: null,
    document_class_confidence: null,
    updated_at: new Date().toISOString(),
    created_at: new Date().toISOString(),
    original_filename: filename,
    error_message: null,
    file_size_bytes: 0,
    mime_type: "unknown",
  };
}

function toArchitectureStatusFromBackend(payload: BackendStatusResponse): ArchitectureStatus {
  return {
    id: payload.document_id,
    status: normalizeStatus(payload.status),
    stage: payload.stage,
    progress_percent: payload.progress_percent,
    profile_available: payload.profile_available,
    chunks_embedded: payload.chunks_embedded,
    warning_summary: payload.warning_summary,
    warnings_count: payload.warnings_count,
    document_class: payload.document_class,
    document_class_confidence: payload.document_class_confidence,
    updated_at: payload.updated_at,
    created_at: payload.created_at,
    original_filename: payload.original_filename || getStoredFilename(),
    error_message: payload.error_summary,
    file_size_bytes: payload.file_size_bytes ?? 0,
    mime_type: payload.mime_type ?? "unknown",
  };
}

function groupAssetsByZone(profile: CanonicalProfilePayload): Map<string, AssetInZone[]> {
  const assetsByZone = new Map<string, AssetInZone[]>();
  for (const asset of profile.assets ?? []) {
    const bucket = assetsByZone.get(asset.zone_id) ?? [];
    bucket.push({
      id: asset.id,
      asset_name: asset.name,
      asset_type: asset.asset_type,
      vendor: asset.vendor ?? null,
      product: asset.product ?? null,
      version: asset.version ?? null,
      criticality: asset.criticality,
    });
    assetsByZone.set(asset.zone_id, bucket);
  }
  return assetsByZone;
}

function toZonesWithAssets(profile: CanonicalProfilePayload): ZoneWithAssets[] {
  const assetsByZone = groupAssetsByZone(profile);
  return (profile.zones ?? []).map((zone) => ({
    id: zone.id,
    zone_name: zone.name,
    zone_type: zone.zone_type,
    description: zone.description ?? null,
    assets: assetsByZone.get(zone.id) ?? [],
  }));
}

function toArchitectureDocument(status: ArchitectureStatus): ArchitectureDocument {
  return {
    id: status.id,
    user_id: "",
    original_filename: status.original_filename,
    file_size_bytes: status.file_size_bytes ?? 0,
    mime_type: status.mime_type ?? "unknown",
    status: status.status,
    profile_confidence: status.document_class_confidence ?? null,
    created_at: status.created_at,
    updated_at: status.updated_at,
    stage: status.stage,
    progress_percent: status.progress_percent,
    profile_available: status.profile_available,
    chunks_embedded: status.chunks_embedded,
    warnings_count: status.warnings_count,
    warning_summary: status.warning_summary,
    error_summary: status.error_message,
    document_class: status.document_class,
    document_class_confidence: status.document_class_confidence,
  };
}

function toArchitectureProfile(
  documentId: string,
  profilePayload: CanonicalProfilePayload | null,
  createdAt: string
): ArchitectureProfile | null {
  if (profilePayload === null) return null;
  return {
    id: documentId,
    document_id: documentId,
    profile_json: {
      ...profilePayload,
      organization_name: profilePayload.organization_name ?? undefined,
      architecture_summary: profilePayload.architecture_summary ?? undefined,
      network_segmentation_notes: profilePayload.network_segmentation_notes ?? undefined,
    },
    version: 1,
    created_at: createdAt,
  };
}

function toFullArchitecture(
  status: ArchitectureStatus,
  profilePayload: CanonicalProfilePayload | null
): FullArchitecture {
  return {
    document: toArchitectureDocument(status),
    profile: toArchitectureProfile(status.id, profilePayload, status.updated_at),
    zones: profilePayload ? toZonesWithAssets(profilePayload) : [],
  };
}

async function getProfilePayload(documentId: string): Promise<CanonicalProfilePayload | null> {
  try {
    const profileResponse = await api.get<BackendProfileResponse>(
      `/architecture/profile/${documentId}`
    );
    return profileResponse.profile;
  } catch (error) {
    if (error instanceof ApiClientError && error.status === 404) {
      return null;
    }
    throw error;
  }
}

export async function uploadArchitectureApi(file: File): Promise<ArchitectureStatus> {
  const formData = new FormData();
  formData.append("file", file);
  const response = await api.upload<BackendUploadResponse>("/architecture/upload", formData);
  setTrackedArchitectureDocumentId(response.document_id);
  setStoredFilename(file.name || "Uploaded document");
  return toArchitectureStatusFromUpload(response, file.name || "Uploaded document");
}

export async function getArchitectureStatusApi(documentId: string): Promise<ArchitectureStatus> {
  try {
    const response = await api.get<BackendStatusResponse>(`/architecture/status/${documentId}`);
    setTrackedArchitectureDocumentId(documentId);
    return toArchitectureStatusFromBackend(response);
  } catch (error) {
    if (error instanceof ApiClientError && error.status === 404) {
      clearTrackedArchitectureDocumentId();
    }
    throw error;
  }
}

export async function getMyArchitectureApi(): Promise<FullArchitecture> {
  const documentId = getTrackedArchitectureDocumentId();
  if (!documentId) {
    throw new ApiClientError(404, {
      detail: "Architecture document not found",
      error_code: "ARCH_DOC_NOT_FOUND",
    });
  }

  const status = await getArchitectureStatusApi(documentId);
  const shouldFetchProfile =
    status.profile_available ||
    status.status === "completed" ||
    status.status === "partial";
  const profilePayload = shouldFetchProfile
    ? await getProfilePayload(documentId)
    : null;
  return toFullArchitecture(status, profilePayload);
}

export async function retryArchitectureApi(documentId: string): Promise<ArchitectureStatus> {
  const response = await api.post<BackendRetryResponse>(`/architecture/retry/${documentId}`);
  setTrackedArchitectureDocumentId(response.document_id);
  const fallbackFilename = getStoredFilename();
  return toArchitectureStatusFromUpload(response, fallbackFilename);
}

export async function deleteArchitectureApi(documentId?: string): Promise<{ message: string }> {
  const resolvedId = documentId ?? getTrackedArchitectureDocumentId();
  if (!resolvedId) {
    throw new ApiClientError(404, {
      detail: "Architecture document not found",
      error_code: "ARCH_DOC_NOT_FOUND",
    });
  }
  const response = await api.delete<{ message: string }>(`/architecture/${resolvedId}`);
  clearTrackedArchitectureDocumentId();
  return response;
}

export async function getArchitectureTemplateApi(): Promise<ArchitectureTemplate> {
  return api.get<ArchitectureTemplate>("/architecture/template");
}
