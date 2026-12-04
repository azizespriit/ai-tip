export interface ArchitectureDocument {
  id: string;
  user_id: string;
  original_filename: string;
  file_size_bytes: number;
  mime_type: string;
  status: DocumentStatus;
  profile_confidence: number | null;
  created_at: string;
  updated_at: string;
  stage: string;
  progress_percent: number;
  profile_available: boolean;
  chunks_embedded: boolean;
  warnings_count: number;
  warning_summary: string | null;
  error_summary: string | null;
  document_class: string | null;
  document_class_confidence: number | null;
}

export interface ArchitectureProfileJson {
  organization_name?: string;
  architecture_summary?: string;
  technologies?: string[];
  security_controls?: string[];
  network_segmentation_notes?: string;
  [key: string]: unknown;
}

export interface ArchitectureProfile {
  id: string;
  document_id: string;
  profile_json: ArchitectureProfileJson;
  version: number;
  created_at: string;
}

export interface AssetInZone {
  id: string;
  asset_name: string;
  asset_type: string;
  vendor: string | null;
  product: string | null;
  version: string | null;
  criticality: string;
}

export interface ZoneWithAssets {
  id: string;
  zone_name: string;
  zone_type: string;
  description: string | null;
  assets: AssetInZone[];
}

export interface FullArchitecture {
  document: ArchitectureDocument;
  profile: ArchitectureProfile | null;
  zones: ZoneWithAssets[];
}

export interface ArchitectureStatus {
  id: string;
  status: DocumentStatus;
  stage: string;
  progress_percent: number;
  profile_available: boolean;
  chunks_embedded: boolean;
  warning_summary: string | null;
  warnings_count: number;
  document_class: string | null;
  document_class_confidence: number | null;
  updated_at: string;
  created_at: string;
  original_filename: string;
  error_message: string | null;
  file_size_bytes: number;
  mime_type: string;
}

export interface ArchitectureTemplate {
  name: string;
  version: string;
  suggested_filename: string;
  mime_type: string;
  description: string;
  checklist: string[];
  content: string;
}

export type BackendDocumentStatus =
  | "uploaded"
  | "extracting"
  | "analyzing"
  | "embedding"
  | "completed"
  | "completed_partial"
  | "failed";

export type DocumentStatus =
  | "uploaded"
  | "extracting"
  | "analyzing"
  | "embedding"
  | "completed"
  | "partial"
  | "failed";

export const TERMINAL_STATUSES: DocumentStatus[] = [
  "completed",
  "partial",
  "failed",
];

export const PROCESSING_STATUSES: DocumentStatus[] = [
  "uploaded",
  "extracting",
  "analyzing",
  "embedding",
];
