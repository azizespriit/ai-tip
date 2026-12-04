"use client";

import * as React from "react";
import Link from "next/link";
import {
  AlertTriangle,
  CheckCircle2,
  Clock3,
  Copy,
  Download,
  FileJson2,
  Layers3,
  RefreshCw,
  ShieldCheck,
  Trash2,
  Upload,
  Sparkles,
  Activity,
  Database,
  Radar,
  ChevronRight,
  Bot,
  BarChart3,
  Ticket,
  ArrowUpRight,
} from "lucide-react";
import { motion, AnimatePresence, useReducedMotion } from "framer-motion";
import { toast } from "sonner";

import { ApiClientError } from "@/lib/api-client";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Progress } from "@/components/ui/progress";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";

import {
  useMyArchitecture,
  useArchitectureTemplate,
  useUploadArchitecture,
  useDeleteArchitecture,
  useRetryArchitecture,
  useArchitectureStatus,
} from "../hooks";
import {
  PROCESSING_STATUSES,
  type ArchitectureStatus,
  type DocumentStatus,
} from "../types";

import { AssetsTable } from "./AssetsTable";
import { FailureState } from "./FailureState";
import { ProcessingStepper } from "./ProcessingStatus";
import { ProfileSummaryCard } from "./ProfileSummaryCard";
import { UploadDropzone } from "./UploadDropzone";
import { ZonesSection } from "./ZonesSection";

const STATUS_PROGRESS: Record<DocumentStatus, number> = {
  uploaded: 10,
  extracting: 35,
  analyzing: 65,
  embedding: 90,
  completed: 100,
  partial: 100,
  failed: 100,
};

const STATUS_LABEL: Record<DocumentStatus, string> = {
  uploaded: "Uploaded",
  extracting: "Extracting text",
  analyzing: "Analyzing profile",
  embedding: "Indexing for RAG",
  completed: "Completed",
  partial: "Partial completion",
  failed: "Failed",
};

function formatDateTime(iso: string) {
  return new Date(iso).toLocaleString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function formatElapsed(ms: number): string {
  const totalSeconds = Math.floor(ms / 1000);
  if (totalSeconds < 60) return `${totalSeconds}s`;
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  if (minutes < 60) return `${minutes}m ${seconds}s`;
  const hours = Math.floor(minutes / 60);
  const mins = minutes % 60;
  return `${hours}h ${mins}m ${seconds}s`;
}

function ElapsedTimer({ startIso }: { startIso: string }) {
  const [elapsed, setElapsed] = React.useState(
    () => Date.now() - new Date(startIso).getTime(),
  );

  React.useEffect(() => {
    const interval = setInterval(() => {
      setElapsed(Date.now() - new Date(startIso).getTime());
    }, 1000);
    return () => clearInterval(interval);
  }, [startIso]);

  return <span>{formatElapsed(Math.max(0, elapsed))}</span>;
}

function getStatusVariant(
  status: DocumentStatus,
): "default" | "secondary" | "destructive" | "outline" {
  if (status === "completed") return "default";
  if (status === "partial") return "secondary";
  if (status === "failed") return "destructive";
  return "outline";
}

function getErrorMessage(error: unknown): string {
  if (error instanceof ApiClientError) {
    const detail =
      typeof error.body === "object" &&
      error.body !== null &&
      "detail" in error.body
        ? String((error.body as { detail?: unknown }).detail ?? "")
        : "";
    return detail || error.message;
  }

  if (error instanceof Error) {
    return error.message;
  }

  return "Unable to load architecture data. Please try again.";
}

const fadeUp = {
  hidden: { opacity: 0, y: 18 },
  visible: { opacity: 1, y: 0 },
};

const staggerContainer = {
  hidden: {},
  visible: {
    transition: {
      staggerChildren: 0.08,
    },
  },
};

function MotionWrapper({
  children,
  delay = 0,
  className,
}: {
  children: React.ReactNode;
  delay?: number;
  className?: string;
}) {
  const reduceMotion = useReducedMotion();

  if (reduceMotion) {
    return <div className={className}>{children}</div>;
  }

  return (
    <motion.div
      className={className}
      initial={{ opacity: 0, y: 18 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.45, ease: "easeOut", delay }}
    >
      {children}
    </motion.div>
  );
}

function AnimatedBackground({ reduceMotion }: { reduceMotion: boolean }) {
  if (reduceMotion) {
    return (
      <div
        aria-hidden
        className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_top_left,rgba(14,165,233,0.10),transparent_25%),radial-gradient(circle_at_bottom,rgba(16,185,129,0.08),transparent_30%)]"
      />
    );
  }

  return (
    <div
      aria-hidden
      className="pointer-events-none absolute inset-0 overflow-hidden"
    >
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_top_left,rgba(14,165,233,0.10),transparent_25%),radial-gradient(circle_at_top_right,rgba(16,185,129,0.08),transparent_28%),radial-gradient(circle_at_bottom,rgba(59,130,246,0.06),transparent_30%)]" />
      <motion.div
        className="absolute -left-16 top-10 h-44 w-44 rounded-full bg-sky-500/10 blur-3xl"
        animate={{ y: [0, -8, 0], x: [0, 10, 0] }}
        transition={{ duration: 8, repeat: Infinity, ease: "easeInOut" }}
      />
      <motion.div
        className="absolute right-0 top-0 h-56 w-56 rounded-full bg-cyan-400/10 blur-3xl"
        animate={{ y: [0, 12, 0], x: [0, -8, 0] }}
        transition={{ duration: 10, repeat: Infinity, ease: "easeInOut" }}
      />
      <motion.div
        className="absolute bottom-0 left-1/3 h-48 w-48 rounded-full bg-emerald-400/10 blur-3xl"
        animate={{ y: [0, -10, 0] }}
        transition={{ duration: 9, repeat: Infinity, ease: "easeInOut" }}
      />
      <div className="absolute inset-0 bg-[linear-gradient(to_right,rgba(255,255,255,0.02)_1px,transparent_1px),linear-gradient(to_bottom,rgba(255,255,255,0.02)_1px,transparent_1px)] bg-[size:32px_32px] opacity-30" />
    </div>
  );
}

export function ArchitecturePage() {
  const reduceMotion = useReducedMotion();
  const templateUploadInputRef = React.useRef<HTMLInputElement>(null);
  const [pendingDocId, setPendingDocId] = React.useState<string | null>(null);
  const [pendingStatus, setPendingStatus] =
    React.useState<DocumentStatus>("uploaded");
  const [showReUpload, setShowReUpload] = React.useState(false);
  const [activeTab, setActiveTab] = React.useState("overview");
  const [templateOpen, setTemplateOpen] = React.useState(false);

  const architecture = useMyArchitecture({ enabled: pendingDocId === null });
  const templateQuery = useArchitectureTemplate(templateOpen);
  const upload = useUploadArchitecture();
  const deleteMutation = useDeleteArchitecture();
  const retryMutation = useRetryArchitecture();
  const trackedDocumentId =
    pendingDocId ?? architecture.data?.document.id ?? null;
  const pollingCurrentStatus = pendingDocId
    ? pendingStatus
    : architecture.data?.document.status;
  const polling = useArchitectureStatus(
    trackedDocumentId,
    pollingCurrentStatus,
  );

  React.useEffect(() => {
    if (!polling.data) return;

    setPendingStatus(polling.data.status);

    if (
      polling.data.status === "completed" ||
      polling.data.status === "partial"
    ) {
      setPendingDocId(null);
      toast.success(
        polling.data.status === "partial"
          ? "Architecture embedded, but profile extraction had issues."
          : "Architecture analysis complete!",
      );
    }

    if (polling.data.status === "failed") {
      toast.error(polling.data.error_message ?? "Processing failed.");
    }
  }, [polling.data]);

  function handleUpload(file: File) {
    upload.mutate(file, {
      onSuccess: (data) => {
        setPendingDocId(data.id);
        setPendingStatus(data.status);
        setShowReUpload(false);
        setActiveTab("overview");
        toast.info("Upload accepted - processing started.");
      },
      onError: (err) => {
        const msg =
          err instanceof ApiClientError
            ? ((err.body as { detail?: string })?.detail ?? err.message)
            : "Upload failed.";
        toast.error(msg);
      },
    });
  }

  function handleDelete() {
    const documentId =
      architecture.data?.document.id ?? pendingDocId ?? undefined;
    deleteMutation.mutate(documentId, {
      onSuccess: () => {
        setPendingDocId(null);
        setShowReUpload(false);
        setActiveTab("overview");
        toast.success("Architecture deleted.");
      },
      onError: () => toast.error("Failed to delete architecture."),
    });
  }

  function handleRetry() {
    const documentId =
      architecture.data?.document.id ?? processingStatus?.id ?? null;
    if (!documentId) {
      setShowReUpload(true);
      setActiveTab("overview");
      return;
    }

    retryMutation.mutate(documentId, {
      onSuccess: (status) => {
        setPendingDocId(status.id);
        setPendingStatus(status.status);
        setShowReUpload(false);
        setActiveTab("overview");
        toast.info("Retry queued - processing restarted.");
      },
      onError: (error) => {
        const message =
          error instanceof ApiClientError
            ? ((error.body as { detail?: string })?.detail ?? error.message)
            : "Retry failed.";
        toast.error(message);
      },
    });
  }

  function handleTemplateUploadPick(
    event: React.ChangeEvent<HTMLInputElement>,
  ) {
    const file = event.target.files?.[0];
    if (!file) return;
    setTemplateOpen(false);
    handleUpload(file);
    event.target.value = "";
  }

  async function handleCopyTemplate() {
    if (!templateQuery.data?.content) return;
    try {
      await navigator.clipboard.writeText(templateQuery.data.content);
      toast.success("Template copied to clipboard.");
    } catch {
      toast.error("Failed to copy template.");
    }
  }

  function handleDownloadTemplate() {
    if (!templateQuery.data?.content) return;
    const blob = new Blob([templateQuery.data.content], {
      type: templateQuery.data.mime_type || "text/plain",
    });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download =
      templateQuery.data.suggested_filename || "architecture_template_v1.txt";
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
    toast.success("Template downloaded.");
  }

  function handleRefresh() {
    // During re-upload processing, refresh the status poll only to avoid
    // redundant profile/status refetch loops.
    if (pendingDocId || isProcessing) {
      polling.refetch();
      return;
    }
    architecture.refetch();
  }

  const architectureError = architecture.error;
  const isArchitectureNotFound =
    architectureError instanceof ApiClientError &&
    architectureError.status === 404;
  const hasArchitectureError = architecture.isError && !isArchitectureNotFound;
  const architectureData = architecture.data;

  let processingStatus: ArchitectureStatus | null = null;
  if (polling.data) {
    processingStatus = polling.data;
  } else if (pendingDocId) {
    processingStatus = {
      id: pendingDocId,
      status: pendingStatus,
      stage: pendingStatus,
      progress_percent: STATUS_PROGRESS[pendingStatus],
      profile_available: false,
      chunks_embedded: false,
      warning_summary: null,
      warnings_count: 0,
      document_class: null,
      document_class_confidence: null,
      updated_at: new Date().toISOString(),
      created_at: new Date().toISOString(),
      original_filename: "Uploaded document",
      error_message: null,
      file_size_bytes: 0,
      mime_type: "unknown",
    };
  } else if (
    architectureData &&
    (PROCESSING_STATUSES.includes(architectureData.document.status) ||
      architectureData.document.status === "failed")
  ) {
    processingStatus = {
      id: architectureData.document.id,
      status: architectureData.document.status,
      stage: architectureData.document.stage,
      progress_percent: architectureData.document.progress_percent,
      profile_available: architectureData.document.profile_available,
      chunks_embedded: architectureData.document.chunks_embedded,
      warning_summary: architectureData.document.warning_summary,
      warnings_count: architectureData.document.warnings_count,
      document_class: architectureData.document.document_class,
      document_class_confidence:
        architectureData.document.document_class_confidence,
      updated_at: architectureData.document.updated_at,
      created_at: architectureData.document.created_at,
      original_filename: architectureData.document.original_filename,
      error_message: architectureData.document.error_summary,
      file_size_bytes: architectureData.document.file_size_bytes,
      mime_type: architectureData.document.mime_type,
    };
  }

  const totalZones = architectureData?.zones.length ?? 0;
  const totalAssets =
    architectureData?.zones.reduce(
      (sum, zone) => sum + zone.assets.length,
      0,
    ) ?? 0;
  const confidence = architectureData?.document.profile_confidence ?? null;
  const confidencePercent =
    confidence == null
      ? 0
      : Math.round(Math.max(0, Math.min(1, confidence)) * 100);
  const highlightedZones = architectureData?.zones.slice(0, 4) ?? [];

  const topStatus: DocumentStatus =
    processingStatus?.status ??
    architectureData?.document.status ??
    (hasArchitectureError ? "failed" : "uploaded");

  const isProcessing =
    processingStatus !== null &&
    PROCESSING_STATUSES.includes(processingStatus.status);

  const isFailed =
    processingStatus !== null && processingStatus.status === "failed";
  const processingProgress =
    processingStatus?.progress_percent ??
    (processingStatus ? STATUS_PROGRESS[processingStatus.status] : 0);

  const hasArchitecture =
    !isProcessing &&
    !isFailed &&
    !!architectureData &&
    (architectureData.document.status === "completed" ||
      architectureData.document.status === "partial");

  const isEmpty =
    !architecture.isLoading &&
    !hasArchitecture &&
    !isProcessing &&
    !isFailed &&
    !hasArchitectureError;

  return (
    <div className="relative min-h-full space-y-6 pb-8">
      <input
        ref={templateUploadInputRef}
        type="file"
        accept=".txt,.pdf,.docx"
        className="hidden"
        onChange={handleTemplateUploadPick}
      />

      <MotionWrapper delay={0}>
        <Card className="relative overflow-hidden border-border/60 bg-background/80 shadow-sm backdrop-blur-xl">
          <AnimatedBackground reduceMotion={!!reduceMotion} />

          <CardHeader className="relative z-10 space-y-6 px-6 py-6 sm:px-8">
            <div className="flex flex-col gap-6 xl:flex-row xl:items-start xl:justify-between">
              <div className="max-w-3xl space-y-4">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge
                    variant="outline"
                    className="border-sky-500/30 bg-sky-500/10 text-sky-700 dark:text-sky-300"
                  >
                    <Sparkles className="mr-1.5 h-3.5 w-3.5" />
                    Architecture Intelligence
                  </Badge>

                  <Badge
                    variant={getStatusVariant(topStatus)}
                    className="gap-1.5"
                  >
                    {topStatus === "completed" ? (
                      <CheckCircle2 className="h-3.5 w-3.5" />
                    ) : topStatus === "failed" ? (
                      <AlertTriangle className="h-3.5 w-3.5" />
                    ) : (
                      <Clock3 className="h-3.5 w-3.5" />
                    )}
                    {STATUS_LABEL[topStatus]}
                  </Badge>

                  {architectureData?.document.updated_at && (
                    <Badge variant="outline" className="bg-background/60">
                      Updated{" "}
                      {formatDateTime(architectureData.document.updated_at)}
                    </Badge>
                  )}

                  {architectureData?.document.created_at &&
                    architectureData?.document.updated_at &&
                    (architectureData.document.status === "completed" ||
                      architectureData.document.status === "partial") && (
                      <Badge variant="outline" className="bg-background/60">
                        <Clock3 className="mr-1.5 h-3.5 w-3.5" />
                        Processed in{" "}
                        {formatElapsed(
                          new Date(
                            architectureData.document.updated_at,
                          ).getTime() -
                            new Date(
                              architectureData.document.created_at,
                            ).getTime(),
                        )}
                      </Badge>
                    )}
                </div>

                <div className="space-y-3">
                  <div className="flex items-center gap-3">
                    <div className="flex h-11 w-11 items-center justify-center rounded-2xl border border-sky-500/20 bg-sky-500/10 shadow-sm">
                      <Radar className="h-5 w-5 text-sky-600 dark:text-sky-300" />
                    </div>
                    <div>
                      <CardTitle className="text-2xl tracking-tight sm:text-3xl xl:text-4xl">
                        Architecture Workspace
                      </CardTitle>
                      <CardDescription className="mt-1 text-sm sm:text-base">
                        Upload, profile, and operationalize infrastructure
                        intelligence for context-aware chatbot analysis and
                        secure threat modeling.
                      </CardDescription>
                    </div>
                  </div>

                  <p className="max-w-2xl text-sm leading-7 text-muted-foreground">
                    This workspace transforms your architecture document into a
                    structured profile, indexed assets, segmented zones, and
                    RAG-ready knowledge that can be consumed across analysis
                    pipelines.
                  </p>
                </div>

                <div className="flex flex-wrap gap-3">
                  <HeroInfoPill
                    icon={<Database className="h-4 w-4" />}
                    label="Structured extraction"
                  />
                  <HeroInfoPill
                    icon={<ShieldCheck className="h-4 w-4" />}
                    label="Threat-aware context"
                  />
                  <HeroInfoPill
                    icon={<Activity className="h-4 w-4" />}
                    label="RAG indexing ready"
                  />
                </div>
              </div>

              <motion.div
                initial={{ opacity: 0, x: 12 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ duration: 0.35 }}
                className="flex flex-wrap items-center gap-2 xl:justify-end"
              >
                <Dialog open={templateOpen} onOpenChange={setTemplateOpen}>
                  <DialogTrigger asChild>
                    <Button
                      variant="outline"
                      size="sm"
                      className="bg-background/70 backdrop-blur"
                    >
                      <FileJson2 className="mr-1.5 h-4 w-4" />
                      Document Template
                    </Button>
                  </DialogTrigger>
                  <DialogContent className="max-h-[90vh] sm:max-w-4xl">
                    <DialogHeader>
                      <DialogTitle>
                        Structured Architecture Document Template
                      </DialogTitle>
                      <DialogDescription>
                        This template is aligned with your backend parser
                        (`ZONE`, `Asset`, and `Flow` sections) for higher
                        profile extraction quality.
                      </DialogDescription>
                    </DialogHeader>

                    {templateQuery.isLoading ? (
                      <div className="space-y-3">
                        <Skeleton className="h-5 w-2/3" />
                        <Skeleton className="h-[18rem] w-full" />
                      </div>
                    ) : templateQuery.isError || !templateQuery.data ? (
                      <Alert variant="destructive">
                        <AlertTriangle className="h-4 w-4" />
                        <AlertTitle>Template unavailable</AlertTitle>
                        <AlertDescription>
                          We could not load the architecture template.
                        </AlertDescription>
                      </Alert>
                    ) : (
                      <div className="space-y-4">
                        <div className="rounded-xl border bg-muted/20 p-3">
                          <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                            Quality checklist
                          </p>
                          <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-muted-foreground">
                            {templateQuery.data.checklist.map((item, idx) => (
                              <li key={idx}>{item}</li>
                            ))}
                          </ul>
                        </div>

                        <ScrollArea className="h-[22rem] rounded-md border bg-muted/25">
                          <pre className="p-4 text-xs leading-5">
                            {templateQuery.data.content}
                          </pre>
                        </ScrollArea>

                        <DialogFooter className="gap-2 sm:justify-between">
                          <p className="text-xs text-muted-foreground">
                            Download, fill with your real infrastructure values,
                            then upload it in this page.
                          </p>
                          <div className="flex items-center gap-2">
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() =>
                                templateUploadInputRef.current?.click()
                              }
                              disabled={upload.isPending}
                            >
                              <Upload className="mr-1.5 h-4 w-4" />
                              Upload filled template
                            </Button>
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={handleCopyTemplate}
                            >
                              <Copy className="mr-1.5 h-4 w-4" />
                              Copy
                            </Button>
                            <Button size="sm" onClick={handleDownloadTemplate}>
                              <Download className="mr-1.5 h-4 w-4" />
                              Download .txt
                            </Button>
                          </div>
                        </DialogFooter>
                      </div>
                    )}
                  </DialogContent>
                </Dialog>

                {hasArchitecture && (
                  <>
                    <Button
                      variant="outline"
                      size="sm"
                      className="bg-background/70 backdrop-blur"
                      onClick={handleRefresh}
                      disabled={architecture.isFetching}
                    >
                      <RefreshCw
                        className={`mr-1.5 h-4 w-4 ${
                          architecture.isFetching ? "animate-spin" : ""
                        }`}
                      />
                      Refresh
                    </Button>

                    <Button
                      variant="outline"
                      size="sm"
                      className="bg-background/70 backdrop-blur"
                      onClick={() => setShowReUpload((value) => !value)}
                    >
                      <Upload className="mr-1.5 h-4 w-4" />
                      {showReUpload ? "Hide upload" : "Re-upload"}
                    </Button>

                    <AlertDialog>
                      <AlertDialogTrigger asChild>
                        <Button variant="destructive" size="sm">
                          <Trash2 className="mr-1.5 h-4 w-4" />
                          Delete
                        </Button>
                      </AlertDialogTrigger>
                      <AlertDialogContent>
                        <AlertDialogHeader>
                          <AlertDialogTitle>
                            Delete architecture?
                          </AlertDialogTitle>
                          <AlertDialogDescription>
                            This permanently removes the uploaded document,
                            extracted profile, and vector embeddings used by
                            RAG. This action cannot be undone.
                          </AlertDialogDescription>
                        </AlertDialogHeader>
                        <AlertDialogFooter>
                          <AlertDialogCancel>Cancel</AlertDialogCancel>
                          <AlertDialogAction
                            onClick={handleDelete}
                            disabled={deleteMutation.isPending}
                          >
                            {deleteMutation.isPending
                              ? "Deleting..."
                              : "Delete"}
                          </AlertDialogAction>
                        </AlertDialogFooter>
                      </AlertDialogContent>
                    </AlertDialog>
                  </>
                )}
              </motion.div>
            </div>

            <motion.div
              variants={staggerContainer}
              initial="hidden"
              animate="visible"
              className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4"
            >
              <MetricCard
                label="Document status"
                value={STATUS_LABEL[topStatus]}
                description="Pipeline execution state"
                accent="status"
                icon={
                  topStatus === "completed" ? (
                    <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                  ) : topStatus === "failed" ? (
                    <AlertTriangle className="h-4 w-4 text-destructive" />
                  ) : (
                    <Clock3 className="h-4 w-4 text-amber-500" />
                  )
                }
              />
              <MetricCard
                label="Detected zones"
                value={String(totalZones)}
                description="Network segmentation map"
                accent="primary"
                icon={<Layers3 className="h-4 w-4 text-primary" />}
              />
              <MetricCard
                label="Indexed assets"
                value={String(totalAssets)}
                description="Searchable infra entities"
                accent="primary"
                icon={<ShieldCheck className="h-4 w-4 text-primary" />}
              />
              <MetricCard
                label="Profile confidence"
                value={
                  confidence == null
                    ? "N/A"
                    : `${(confidence * 100).toFixed(0)}%`
                }
                description="Extraction confidence score"
                accent="success"
                icon={<FileJson2 className="h-4 w-4 text-primary" />}
              />
            </motion.div>
          </CardHeader>
        </Card>
      </MotionWrapper>

      <AnimatePresence mode="wait">
        {hasArchitectureError && (
          <motion.div
            key="architecture-error"
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            transition={{ duration: 0.25 }}
          >
            <Alert variant="destructive">
              <AlertTriangle className="h-4 w-4" />
              <AlertTitle>Could not load architecture</AlertTitle>
              <AlertDescription>
                {getErrorMessage(architectureError)}
              </AlertDescription>
              <div className="mt-3">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleRefresh}
                  disabled={architecture.isFetching || polling.isFetching}
                >
                  Retry request
                </Button>
              </div>
            </Alert>
          </motion.div>
        )}
      </AnimatePresence>

      <AnimatePresence mode="wait">
        {isProcessing && processingStatus && (
          <motion.div
            key="processing"
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            transition={{ duration: 0.3 }}
          >
            <Card className="border-border/60 shadow-sm">
              <CardHeader className="pb-4">
                <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
                  <div>
                    <CardTitle className="text-base">
                      Processing in progress
                    </CardTitle>
                    <CardDescription>
                      {processingStatus.original_filename} is currently being
                      parsed, profiled, and indexed.
                    </CardDescription>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <Badge
                      variant="outline"
                      className="w-fit border-sky-500/30 bg-sky-500/10 text-sky-700 dark:text-sky-300"
                    >
                      Live pipeline
                    </Badge>
                    <Badge variant="outline" className="w-fit bg-background/60">
                      <Clock3 className="mr-1.5 h-3 w-3" />
                      <ElapsedTimer startIso={processingStatus.created_at} />
                    </Badge>
                  </div>
                </div>
              </CardHeader>

              <CardContent className="space-y-5">
                <div className="rounded-2xl border bg-muted/20 p-4">
                  <div className="mb-3 flex items-center justify-between text-xs text-muted-foreground">
                    <span>
                      Current stage: {STATUS_LABEL[processingStatus.status]}
                    </span>
                    <span>{processingProgress}%</span>
                  </div>

                  <div className="relative">
                    <Progress
                      value={processingProgress}
                      aria-label={`Architecture processing progress ${processingProgress} percent`}
                      className="h-2.5"
                    />
                    <motion.div
                      className="absolute inset-y-0 left-0 rounded-full bg-white/20"
                      style={{
                        width: `${processingProgress}%`,
                      }}
                      animate={{ opacity: [0.25, 0.55, 0.25] }}
                      transition={{ duration: 1.8, repeat: Infinity }}
                    />
                  </div>
                </div>

                <Separator />
                <ProcessingStepper
                  status={processingStatus}
                  onCancel={() => deleteMutation.mutate(processingStatus!.id)}
                  isCancelling={deleteMutation.isPending}
                />
              </CardContent>
            </Card>
          </motion.div>
        )}
      </AnimatePresence>

      <AnimatePresence mode="wait">
        {isFailed && processingStatus && (
          <motion.div
            key="failed-state"
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            transition={{ duration: 0.25 }}
          >
            <FailureState
              status={processingStatus}
              onRetry={handleRetry}
              onCancel={handleDelete}
            />
          </motion.div>
        )}
      </AnimatePresence>

      {architecture.isLoading && <LoadingSkeleton />}

      <AnimatePresence mode="wait">
        {isEmpty && (
          <motion.div
            key="empty-state"
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            transition={{ duration: 0.35 }}
            className="grid gap-4 xl:grid-cols-[1.2fr_1fr]"
          >
            <Card className="overflow-hidden border-border/60">
              <CardHeader className="relative">
                <div
                  aria-hidden
                  className="absolute inset-0 bg-gradient-to-br from-sky-500/5 via-transparent to-emerald-500/5"
                />
                <div className="relative">
                  <CardTitle className="text-lg">
                    Upload your architecture blueprint
                  </CardTitle>
                  <CardDescription className="max-w-2xl">
                    Upload a PDF, DOCX, or TXT file to build your architecture
                    profile, index document chunks for RAG, and unlock
                    context-aware threat analysis.
                  </CardDescription>
                </div>
              </CardHeader>

              <CardContent className="space-y-4 text-sm text-muted-foreground">
                <FeatureRow text="Automatic extraction of zones, assets, and controls." />
                <FeatureRow text="Chunk embedding pipeline for reliable RAG answers." />
                <FeatureRow text="Secure single-tenant architecture profile linked to your user account." />

                <div className="rounded-xl border bg-muted/20 p-4">
                  <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                    Recommended document quality
                  </p>
                  <p className="text-sm leading-6">
                    Use structured documents with clear sections, trust
                    boundaries, zone names, asset inventories, and security
                    controls for better extraction fidelity.
                  </p>
                </div>
              </CardContent>
            </Card>

            <motion.div
              initial={{ opacity: 0, scale: 0.985 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.35 }}
            >
              <UploadDropzone
                onFileAccepted={handleUpload}
                isUploading={upload.isPending}
              />
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      <AnimatePresence mode="wait">
        {hasArchitecture && architectureData && (
          <motion.div
            key="has-architecture"
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            transition={{ duration: 0.35 }}
            className="space-y-6"
          >
            <AnimatePresence>
              {showReUpload && (
                <motion.div
                  key="reupload"
                  initial={{ opacity: 0, height: 0, y: -8 }}
                  animate={{ opacity: 1, height: "auto", y: 0 }}
                  exit={{ opacity: 0, height: 0, y: -8 }}
                  transition={{ duration: 0.25 }}
                >
                  <Card className="border-border/60">
                    <CardHeader className="pb-3">
                      <CardTitle className="text-sm">
                        Replace current architecture
                      </CardTitle>
                      <CardDescription>
                        Uploading a new file will replace the existing document
                        and re-index vector context.
                      </CardDescription>
                    </CardHeader>
                    <CardContent>
                      <UploadDropzone
                        onFileAccepted={handleUpload}
                        isUploading={upload.isPending}
                        compact
                      />
                    </CardContent>
                  </Card>
                </motion.div>
              )}
            </AnimatePresence>

            {architectureData.document.status === "partial" && (
              <Alert>
                <AlertTriangle className="h-4 w-4" />
                <AlertTitle>
                  Profile extracted with partial completion
                </AlertTitle>
                <AlertDescription>
                  Embeddings are available for RAG, but some profile fields may
                  be missing or incomplete. You can re-upload for a cleaner
                  parse.
                </AlertDescription>
              </Alert>
            )}

            <Tabs value={activeTab} onValueChange={setActiveTab}>
              <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
                <TabsList className="grid w-full grid-cols-2 md:w-auto md:grid-cols-4">
                  <TabsTrigger value="overview">Overview</TabsTrigger>
                  <TabsTrigger value="zones">Zones</TabsTrigger>
                  <TabsTrigger value="assets">Assets</TabsTrigger>
                  <TabsTrigger value="raw">Raw JSON</TabsTrigger>
                </TabsList>

                <div className="hidden items-center gap-2 text-xs text-muted-foreground md:flex">
                  <ChevronRight className="h-3.5 w-3.5" />
                  Profile loaded and query-ready
                </div>
              </div>

              <TabsContent value="overview" className="space-y-4 pt-4">
                <motion.div
                  key="overview-content"
                  variants={fadeUp}
                  initial="hidden"
                  animate="visible"
                  transition={{ duration: 0.28 }}
                  className="grid gap-4 xl:grid-cols-[minmax(0,1.8fr)_minmax(0,1fr)]"
                >
                  <div className="space-y-4">
                    <ProfileSummaryCard data={architectureData} />

                    <Card className="overflow-hidden border-border/60">
                      <CardHeader>
                        <CardTitle className="text-sm">
                          Topology snapshot
                        </CardTitle>
                        <CardDescription>
                          Quick zone coverage extracted from the latest profile.
                        </CardDescription>
                      </CardHeader>
                      <CardContent className="space-y-2">
                        {highlightedZones.length > 0 ? (
                          highlightedZones.map((zone) => (
                            <div
                              key={zone.id}
                              className="flex items-center justify-between rounded-lg border bg-muted/20 px-3 py-2"
                            >
                              <div className="flex min-w-0 flex-col">
                                <span className="truncate text-sm font-medium">
                                  {zone.zone_name}
                                </span>
                                <span className="text-xs text-muted-foreground">
                                  {zone.description ?? "No description"}
                                </span>
                              </div>
                              <div className="ml-3 flex shrink-0 items-center gap-2">
                                <Badge variant="outline">
                                  {zone.zone_type}
                                </Badge>
                                <Badge variant="secondary">
                                  {zone.assets.length} assets
                                </Badge>
                              </div>
                            </div>
                          ))
                        ) : (
                          <p className="text-sm text-muted-foreground">
                            No zones detected yet.
                          </p>
                        )}
                      </CardContent>
                    </Card>
                  </div>

                  <div className="space-y-4">
                    <Card className="overflow-hidden border-border/60">
                      <CardHeader>
                        <CardTitle className="text-sm">
                          Pipeline health
                        </CardTitle>
                        <CardDescription>
                          Operational readiness for architecture-aware modules.
                        </CardDescription>
                      </CardHeader>
                      <CardContent className="space-y-4">
                        <div className="space-y-2">
                          <div className="flex items-center justify-between text-xs text-muted-foreground">
                            <span>Knowledge indexing completion</span>
                            <span>100%</span>
                          </div>
                          <Progress
                            value={100}
                            aria-label="RAG indexing completion"
                          />
                        </div>

                        <div className="space-y-2">
                          <div className="flex items-center justify-between text-xs text-muted-foreground">
                            <span>Profile extraction confidence</span>
                            <span>
                              {confidence == null
                                ? "N/A"
                                : `${confidencePercent}%`}
                            </span>
                          </div>
                          <Progress
                            value={confidence == null ? 0 : confidencePercent}
                            aria-label="Profile extraction confidence"
                          />
                        </div>

                        <Separator />
                        <div className="flex flex-wrap items-center gap-2">
                          <Badge
                            variant={getStatusVariant(
                              architectureData.document.status,
                            )}
                          >
                            {STATUS_LABEL[architectureData.document.status]}
                          </Badge>
                          <Badge variant="outline">RAG context ready</Badge>
                        </div>
                      </CardContent>
                    </Card>

                    <Card className="border-border/60">
                      <CardHeader>
                        <CardTitle className="text-sm">Module links</CardTitle>
                        <CardDescription>
                          Jump directly to modules powered by this profile.
                        </CardDescription>
                      </CardHeader>
                      <CardContent className="space-y-2">
                        <ModuleLink
                          href="/dashboard/chatbot"
                          icon={<Bot className="h-4 w-4" />}
                          title="Chatbot assistant"
                          subtitle="Ask architecture-aware questions"
                        />
                        <ModuleLink
                          href="/dashboard/threats"
                          icon={<BarChart3 className="h-4 w-4" />}
                          title="Threat scoring"
                          subtitle="View architecture-matched threats"
                        />
                        <ModuleLink
                          href="/dashboard/tickets"
                          icon={<Ticket className="h-4 w-4" />}
                          title="Ticket operations"
                          subtitle="Escalate and track response actions"
                        />
                      </CardContent>
                    </Card>
                  </div>
                </motion.div>
              </TabsContent>

              <TabsContent value="zones" className="space-y-4 pt-4">
                <motion.div
                  key="zones-content"
                  variants={fadeUp}
                  initial="hidden"
                  animate="visible"
                  transition={{ duration: 0.28 }}
                >
                  {architectureData.zones.length > 0 ? (
                    <ZonesSection zones={architectureData.zones} />
                  ) : (
                    <Card>
                      <CardHeader>
                        <CardTitle className="text-sm">
                          No zones detected
                        </CardTitle>
                        <CardDescription>
                          The uploaded document did not yield a structured zone
                          map.
                        </CardDescription>
                      </CardHeader>
                    </Card>
                  )}
                </motion.div>
              </TabsContent>

              <TabsContent value="assets" className="space-y-4 pt-4">
                <motion.div
                  key="assets-content"
                  variants={fadeUp}
                  initial="hidden"
                  animate="visible"
                  transition={{ duration: 0.28 }}
                >
                  <AssetsTable zones={architectureData.zones} />
                </motion.div>
              </TabsContent>

              <TabsContent value="raw" className="space-y-4 pt-4">
                <motion.div
                  key="raw-content"
                  variants={fadeUp}
                  initial="hidden"
                  animate="visible"
                  transition={{ duration: 0.28 }}
                >
                  {architectureData.profile ? (
                    <Card className="border-border/60">
                      <CardHeader>
                        <div className="flex items-center justify-between gap-3">
                          <div>
                            <CardTitle className="text-sm">
                              Raw profile payload
                            </CardTitle>
                            <CardDescription>
                              Backend extraction payload for troubleshooting and
                              QA.
                            </CardDescription>
                          </div>
                          <Tooltip>
                            <TooltipTrigger asChild>
                              <Badge variant="outline" className="shrink-0">
                                JSON
                              </Badge>
                            </TooltipTrigger>
                            <TooltipContent>
                              Source: /api/v1/architecture/status/{"{id}"} +
                              /api/v1/architecture/profile/{"{id}"}
                            </TooltipContent>
                          </Tooltip>
                        </div>
                      </CardHeader>

                      <CardContent>
                        <Accordion
                          type="single"
                          collapsible
                          defaultValue="profile"
                        >
                          <AccordionItem value="profile">
                            <AccordionTrigger className="text-sm hover:no-underline">
                              Profile JSON
                            </AccordionTrigger>
                            <AccordionContent className="space-y-3">
                              <ScrollArea className="h-[24rem] rounded-md border bg-muted/30">
                                <pre className="p-4 text-xs leading-5">
                                  {JSON.stringify(
                                    architectureData.profile.profile_json,
                                    null,
                                    2,
                                  )}
                                </pre>
                              </ScrollArea>
                            </AccordionContent>
                          </AccordionItem>

                          <AccordionItem value="document">
                            <AccordionTrigger className="text-sm hover:no-underline">
                              Document metadata
                            </AccordionTrigger>
                            <AccordionContent>
                              <div className="grid gap-3 text-sm sm:grid-cols-2">
                                <MetaLine
                                  label="Document ID"
                                  value={architectureData.document.id}
                                />
                                <MetaLine
                                  label="MIME type"
                                  value={architectureData.document.mime_type}
                                />
                                <MetaLine
                                  label="Created"
                                  value={formatDateTime(
                                    architectureData.document.created_at,
                                  )}
                                />
                                <MetaLine
                                  label="Updated"
                                  value={formatDateTime(
                                    architectureData.document.updated_at,
                                  )}
                                />
                              </div>
                            </AccordionContent>
                          </AccordionItem>
                        </Accordion>
                      </CardContent>
                    </Card>
                  ) : (
                    <Card>
                      <CardHeader>
                        <CardTitle className="text-sm">
                          No profile payload
                        </CardTitle>
                        <CardDescription>
                          This architecture has not produced a profile JSON
                          object.
                        </CardDescription>
                      </CardHeader>
                    </Card>
                  )}
                </motion.div>
              </TabsContent>
            </Tabs>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

function HeroInfoPill({
  icon,
  label,
}: {
  icon: React.ReactNode;
  label: string;
}) {
  return (
    <div className="inline-flex items-center gap-2 rounded-full border bg-background/70 px-3 py-1.5 text-xs text-muted-foreground shadow-sm backdrop-blur">
      <span className="text-foreground/80">{icon}</span>
      <span>{label}</span>
    </div>
  );
}

function ModuleLink({
  href,
  icon,
  title,
  subtitle,
}: {
  href: string;
  icon: React.ReactNode;
  title: string;
  subtitle: string;
}) {
  return (
    <Link
      href={href}
      className="group flex items-center justify-between rounded-lg border bg-muted/20 px-3 py-2.5 transition-colors hover:bg-muted/40"
    >
      <div className="flex items-center gap-2">
        <span className="rounded-md border bg-background p-1.5 text-primary">
          {icon}
        </span>
        <div className="min-w-0">
          <p className="text-sm font-medium">{title}</p>
          <p className="truncate text-xs text-muted-foreground">{subtitle}</p>
        </div>
      </div>
      <ArrowUpRight className="h-4 w-4 text-muted-foreground transition-transform group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-foreground" />
    </Link>
  );
}

function FeatureRow({ text }: { text: string }) {
  return (
    <motion.div
      whileHover={{ x: 2 }}
      transition={{ duration: 0.15 }}
      className="flex items-start gap-2"
    >
      <CheckCircle2 className="mt-0.5 h-4 w-4 text-emerald-500" />
      <span>{text}</span>
    </motion.div>
  );
}

function MetricCard({
  label,
  value,
  description,
  icon,
  accent = "primary",
}: {
  label: string;
  value: string;
  description: string;
  icon: React.ReactNode;
  accent?: "primary" | "success" | "status";
}) {
  const accentClass =
    accent === "success"
      ? "from-emerald-500/10 to-transparent"
      : accent === "status"
        ? "from-sky-500/10 to-transparent"
        : "from-primary/10 to-transparent";

  return (
    <motion.div variants={fadeUp}>
      <motion.div
        whileHover={{ y: -4, scale: 1.01 }}
        transition={{ duration: 0.18, ease: "easeOut" }}
      >
        <Card className="group relative overflow-hidden border-border/60 bg-background/80 shadow-sm transition-all duration-200 hover:shadow-md">
          <div
            aria-hidden
            className={`absolute inset-0 bg-gradient-to-br ${accentClass} opacity-80`}
          />
          <div
            aria-hidden
            className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-primary/40 to-transparent"
          />
          <CardContent className="relative p-4">
            <div className="flex items-start justify-between gap-3">
              <div className="space-y-1.5">
                <p className="text-[11px] font-medium uppercase tracking-[0.18em] text-muted-foreground">
                  {label}
                </p>
                <p className="text-xl font-semibold leading-tight tracking-tight">
                  {value}
                </p>
                <p className="text-xs text-muted-foreground">{description}</p>
              </div>

              <div className="rounded-xl border bg-background/80 p-2.5 shadow-sm transition-transform duration-200 group-hover:scale-105">
                {icon}
              </div>
            </div>
          </CardContent>
        </Card>
      </motion.div>
    </motion.div>
  );
}

function MetaLine({ label, value }: { label: string; value: string }) {
  return (
    <motion.div
      whileHover={{ y: -2 }}
      transition={{ duration: 0.15 }}
      className="space-y-1 rounded-xl border bg-muted/30 p-3"
    >
      <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
        {label}
      </p>
      <p className="break-words text-sm">{value}</p>
    </motion.div>
  );
}

function LoadingSkeleton() {
  return (
    <div className="space-y-4">
      <Card className="overflow-hidden border-border/60">
        <CardHeader className="space-y-4">
          <div className="flex flex-wrap gap-2">
            <Skeleton className="h-6 w-44 rounded-full" />
            <Skeleton className="h-6 w-28 rounded-full" />
          </div>
          <Skeleton className="h-10 w-80" />
          <Skeleton className="h-4 w-full max-w-2xl" />
          <Skeleton className="h-4 w-full max-w-xl" />
        </CardHeader>
        <CardContent>
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
            <Skeleton className="h-28 rounded-xl" />
            <Skeleton className="h-28 rounded-xl" />
            <Skeleton className="h-28 rounded-xl" />
            <Skeleton className="h-28 rounded-xl" />
          </div>
        </CardContent>
      </Card>

      <Skeleton className="h-12 w-full rounded-xl" />
      <Skeleton className="h-72 w-full rounded-xl" />
    </div>
  );
}
