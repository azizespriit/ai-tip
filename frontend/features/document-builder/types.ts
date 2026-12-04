// Types mirroring backend document-builder API contract

export interface ProgressInfo {
  current: number;
  total: number;
  label: string;
  percent: number;
}

export interface QuestionSchema {
  question_id: string;
  step: "metadata" | "zones" | "assets" | "flows" | "review";
  title: string;
  description?: string | null;
  input_type:
    | "text"
    | "textarea"
    | "yes_no"
    | "radio"
    | "select"
    | "zone_editor"
    | "asset_editor"
    | "service_editor"
    | "flow_editor"
    | "review";
  required: boolean;
  options?: { label: string; value: string }[] | null;
  default_value?: any;
  context_label?: string | null;
  allow_skip: boolean;
  progress: ProgressInfo;
}

export interface PreviewItem {
  label: string;
  value: string;
  sub_items?: { label: string; value: string }[] | null;
}

export interface PreviewSection {
  title: string;
  complete: boolean;
  items: PreviewItem[];
}

export interface BuilderSessionResponse {
  id: string;
  status: "active" | "completed" | "abandoned";
  draft: Record<string, any>;
  current_question: QuestionSchema | null;
  preview_sections: PreviewSection[];
  progress: ProgressInfo;
}

export interface FinalizeResponse {
  document_id: string;
  status: string;
  message: string;
}

export interface AnswerRequest {
  answer: any;
}
