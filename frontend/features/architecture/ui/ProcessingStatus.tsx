"use client";

import {
  Loader2,
  CheckCircle2,
  Circle,
  FileUp,
  FileSearch,
  Brain,
  Database,
  X,
} from "lucide-react";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { cn } from "@/lib/utils";
import type { ArchitectureStatus, DocumentStatus } from "../types";

interface Step {
  key: string;
  label: string;
  description: string;
  icon: React.ElementType;
}

const STEPS: Step[] = [
  {
    key: "uploaded",
    label: "File Uploaded",
    description: "Document received and queued for processing",
    icon: FileUp,
  },
  {
    key: "extracting",
    label: "Text Extracted",
    description: "Reading and extracting text content",
    icon: FileSearch,
  },
  {
    key: "analyzing",
    label: "Architecture Analyzed",
    description: "LLM extracting zones, assets, and profile",
    icon: Brain,
  },
  {
    key: "embedding",
    label: "Knowledge Indexed",
    description: "Generating embeddings for RAG chatbot",
    icon: Database,
  },
];

const STATUS_ORDER: Record<string, number> = {
  uploaded: 0,
  extracting: 1,
  analyzing: 2,
  embedding: 3,
  completed: 4,
  partial: 4,
  failed: -1,
};

function getStepState(
  stepIndex: number,
  currentStatus: DocumentStatus,
): "completed" | "active" | "pending" {
  const currentOrder = STATUS_ORDER[currentStatus] ?? -1;
  if (currentOrder > stepIndex) return "completed";
  if (currentOrder === stepIndex) return "active";
  return "pending";
}

function stageLabel(stage: string): string {
  const labels: Record<string, string> = {
    upload: "Queued",
    extract_text: "Reading document…",
    classify_document: "Classifying document…",
    extract_candidate_zones: "Extracting zones…",
    extract_zone_assets: "Extracting assets…",
    normalize_profile: "Normalizing profile…",
    embed_upsert: "Indexing for search…",
    finalize: "Finalizing…",
  };
  return labels[stage] ?? stage.replace(/_/g, " ");
}

interface ProcessingStepperProps {
  status: ArchitectureStatus;
  onCancel?: () => void;
  isCancelling?: boolean;
}

export function ProcessingStepper({ status, onCancel, isCancelling }: ProcessingStepperProps) {
  const phase = status.status;

  return (
    <Card className="mx-auto w-full max-w-xl" role="status" aria-live="polite">
      <CardHeader>
        <CardTitle className="text-lg">Processing Your Document</CardTitle>
        <CardDescription>
          {status.original_filename} — analyzing your architecture
        </CardDescription>
        <div className="mt-3 space-y-1.5">
          <div className="flex items-center justify-between text-xs text-muted-foreground">
            <span>{stageLabel(status.stage)}</span>
            <span className="font-medium tabular-nums">{status.progress_percent}%</span>
          </div>
          <Progress value={status.progress_percent} className="h-1.5" />
        </div>
      </CardHeader>
      <CardContent>
        <div className="relative space-y-0">
          {STEPS.map((step, index) => {
            const state = getStepState(index, phase);
            const Icon = step.icon;
            const isLast = index === STEPS.length - 1;

            return (
              <div key={step.key} className="relative flex gap-4">
                {/* Vertical line connector */}
                {!isLast && (
                  <div
                    className={cn(
                      "absolute left-3.5 top-8 h-[calc(100%-16px)] w-0.5",
                      state === "completed"
                        ? "bg-primary"
                        : "bg-muted-foreground/20",
                    )}
                  />
                )}

                {/* Step icon */}
                <div className="relative z-10 flex h-8 w-8 shrink-0 items-center justify-center">
                  {state === "completed" ? (
                    <CheckCircle2 className="h-7 w-7 text-primary" />
                  ) : state === "active" ? (
                    <div className="flex h-7 w-7 items-center justify-center rounded-full border-2 border-primary bg-primary/10">
                      <Loader2 className="h-4 w-4 animate-spin text-primary" />
                    </div>
                  ) : (
                    <Circle className="h-7 w-7 text-muted-foreground/30" />
                  )}
                </div>

                {/* Step content */}
                <div className={cn("pb-6", isLast && "pb-0")}>
                  <div className="flex items-center gap-2">
                    <Icon
                      className={cn(
                        "h-4 w-4",
                        state === "completed"
                          ? "text-primary"
                          : state === "active"
                            ? "text-foreground"
                            : "text-muted-foreground/50",
                      )}
                    />
                    <p
                      className={cn(
                        "text-sm font-medium",
                        state === "pending" && "text-muted-foreground/50",
                      )}
                    >
                      {step.label}
                    </p>
                  </div>
                  <p
                    className={cn(
                      "mt-0.5 text-xs",
                      state === "active"
                        ? "text-muted-foreground"
                        : "text-muted-foreground/50",
                    )}
                  >
                    {step.description}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
        {onCancel && (
          <div className="mt-4 flex justify-end border-t border-border/50 pt-3">
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={onCancel}
              disabled={isCancelling}
              className="gap-1.5 text-destructive hover:bg-destructive/10 hover:text-destructive"
            >
              {isCancelling ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <X className="h-3.5 w-3.5" />
              )}
              Cancel Processing
            </Button>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
