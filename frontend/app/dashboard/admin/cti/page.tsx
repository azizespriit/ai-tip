"use client";

import * as React from "react";
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  CircleHelp,
  Clock,
  Database,
  FileText,
  Globe,
  MoreHorizontal,
  Play,
  Plus,
  RefreshCcw,
  Rss,
  Search,
  Settings2,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Trash2,
  TrendingUp,
  Wifi,
  WifiOff,
  X,
  Zap,
} from "lucide-react";
import { toast } from "sonner";

import {
  Alert,
  AlertAction,
  AlertDescription,
  AlertTitle,
} from "@/components/ui/alert";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import {
  InputGroup,
  InputGroupAddon,
  InputGroupInput,
} from "@/components/ui/input-group";
import { Label } from "@/components/ui/label";
import { Progress } from "@/components/ui/progress";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetFooter,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet";
import { Switch } from "@/components/ui/switch";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { DataTable, type DataTableColumn } from "@/shared/ui/data-table";
import {
  useBulkActivateSources,
  useBulkDeleteSources,
  useCreateSource,
  useDeleteSource,
  useJobsWithLimit,
  useSources,
  useTriggerIngestion,
} from "@/features/threats/hooks";
import type {
  CTISource,
  CTISourceCreate,
  IngestionJob,
} from "@/features/threats/types";

// ── Types ─────────────────────────────────────────────────────

type StatusFilter = "all" | "active" | "inactive";
type SourceTypeFilter = "all" | "rss" | "api" | "manual";
type TrustFilter = "all" | "high" | "medium" | "low";
type JobStatusFilter = "all" | "running" | "completed" | "failed";
type JobTypeFilter = "all" | "fetch" | "clean" | "extract" | "enrich" | "embed";

const EMPTY_FORM: CTISourceCreate = {
  name: "",
  source_type: "rss",
  api_subtype: null,
  url: "",
  trust_level: "medium",
  fetch_interval: 3600,
  is_active: true,
};

// ── Utility Functions ──────────────────────────────────────────

function formatDateTime(value: string | null): string {
  if (!value) return "Never";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Invalid date";
  return new Intl.DateTimeFormat("en-US", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

function formatRelativeTime(value: string | null): string {
  if (!value) return "Never";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Invalid";
  const diffMs = Date.now() - date.getTime();
  const diffMins = Math.floor(diffMs / 60000);
  if (diffMins < 1) return "Just now";
  if (diffMins < 60) return `${diffMins}m ago`;
  const diffHours = Math.floor(diffMins / 60);
  if (diffHours < 24) return `${diffHours}h ago`;
  const diffDays = Math.floor(diffHours / 24);
  return `${diffDays}d ago`;
}

function fetchHealthLevel(
  lastFetchedAt: string | null,
): "fresh" | "stale" | "dead" | "never" {
  if (!lastFetchedAt) return "never";
  const diffMs = Date.now() - new Date(lastFetchedAt).getTime();
  const diffHours = diffMs / 3600000;
  if (diffHours < 6) return "fresh";
  if (diffHours < 24) return "stale";
  return "dead";
}

function formatFetchInterval(seconds: number): string {
  if (seconds < 60) return `${seconds}s`;
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes}m`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours}h`;
  return `${Math.floor(hours / 24)}d`;
}

function filterSources(
  sources: CTISource[],
  filters: {
    query: string;
    status: StatusFilter;
    sourceType: SourceTypeFilter;
    trust: TrustFilter;
  },
) {
  const { query, status, sourceType, trust } = filters;
  const normalized = query.trim().toLowerCase();

  return sources.filter((source) => {
    const matchesQuery =
      normalized.length === 0
        ? true
        : source.name.toLowerCase().includes(normalized) ||
          source.url.toLowerCase().includes(normalized);

    const matchesStatus =
      status === "all"
        ? true
        : status === "active"
          ? source.is_active
          : !source.is_active;

    const matchesType =
      sourceType === "all" ? true : source.source_type === sourceType;
    const matchesTrust = trust === "all" ? true : source.trust_level === trust;

    return matchesQuery && matchesStatus && matchesType && matchesTrust;
  });
}

function formatDuration(
  startedAt: string | null,
  completedAt: string | null,
): string {
  if (!startedAt) return "n/a";
  const start = new Date(startedAt).getTime();
  const end = completedAt ? new Date(completedAt).getTime() : Date.now();
  if (Number.isNaN(start) || Number.isNaN(end) || end < start) return "n/a";
  const diffSeconds = Math.floor((end - start) / 1000);
  if (diffSeconds < 60) return `${diffSeconds}s`;
  const minutes = Math.floor(diffSeconds / 60);
  const seconds = diffSeconds % 60;
  if (minutes < 60) return `${minutes}m ${seconds}s`;
  const hours = Math.floor(minutes / 60);
  const remainingMinutes = minutes % 60;
  return `${hours}h ${remainingMinutes}m`;
}

function filterJobs(
  jobs: IngestionJob[],
  filters: {
    query: string;
    status: JobStatusFilter;
    jobType: JobTypeFilter;
    sourceId: string;
    sourceNameById: Map<string, string>;
  },
) {
  const { query, status, jobType, sourceId, sourceNameById } = filters;
  const normalizedQuery = query.trim().toLowerCase();
  return jobs.filter((job) => {
    const sourceName = job.source_id
      ? (sourceNameById.get(job.source_id) ?? "Unknown source")
      : "All sources";
    const matchesQuery =
      normalizedQuery.length === 0
        ? true
        : job.id.toLowerCase().includes(normalizedQuery) ||
          sourceName.toLowerCase().includes(normalizedQuery) ||
          (job.error_message ?? "").toLowerCase().includes(normalizedQuery);

    const matchesStatus = status === "all" ? true : job.status === status;
    const matchesType = jobType === "all" ? true : job.job_type === jobType;
    const matchesSource =
      sourceId === "all" ? true : job.source_id === sourceId;
    return matchesQuery && matchesStatus && matchesType && matchesSource;
  });
}

// ── Sub-Components ─────────────────────────────────────────────

function SourceTypeBadge({ source }: { source: CTISource }) {
  if (source.source_type === "rss") {
    return (
      <span className="inline-flex items-center gap-1 rounded-md border border-sky-500/30 bg-sky-500/10 px-2 py-0.5 text-[11px] font-medium text-sky-400">
        <Rss className="size-3" />
        RSS
      </span>
    );
  }
  if (source.source_type === "api") {
    const label = source.api_subtype ? source.api_subtype.toUpperCase() : "API";
    return (
      <span className="inline-flex items-center gap-1 rounded-md border border-violet-500/30 bg-violet-500/10 px-2 py-0.5 text-[11px] font-medium text-violet-400">
        <Globe className="size-3" />
        {label}
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-md border border-border bg-muted/60 px-2 py-0.5 text-[11px] font-medium text-muted-foreground">
      <Database className="size-3" />
      MANUAL
    </span>
  );
}

function TrustBadge({ level }: { level: "high" | "medium" | "low" }) {
  if (level === "high") {
    return (
      <span className="inline-flex items-center gap-1 rounded-md border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-[11px] font-medium text-emerald-400">
        <ShieldCheck className="size-3" />
        HIGH
      </span>
    );
  }
  if (level === "medium") {
    return (
      <span className="inline-flex items-center gap-1 rounded-md border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 text-[11px] font-medium text-amber-400">
        <Shield className="size-3" />
        MED
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-md border border-rose-500/30 bg-rose-500/10 px-2 py-0.5 text-[11px] font-medium text-rose-400">
      <ShieldAlert className="size-3" />
      LOW
    </span>
  );
}

function FetchHealthCell({ source }: { source: CTISource }) {
  const health = fetchHealthLevel(source.last_fetched_at);
  const relative = formatRelativeTime(source.last_fetched_at);
  const absolute = formatDateTime(source.last_fetched_at);

  const dotClass =
    health === "fresh"
      ? "bg-emerald-400"
      : health === "stale"
        ? "bg-amber-400"
        : health === "dead"
          ? "bg-rose-500"
          : "bg-muted-foreground/40";

  const textClass =
    health === "fresh"
      ? "text-emerald-400"
      : health === "stale"
        ? "text-amber-400"
        : health === "dead"
          ? "text-rose-400"
          : "text-muted-foreground";

  return (
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger asChild>
          <div className="flex items-center gap-1.5 cursor-default">
            <span className={`size-1.5 rounded-full shrink-0 ${dotClass}`} />
            <span className={`text-xs tabular-nums ${textClass}`}>
              {relative}
            </span>
          </div>
        </TooltipTrigger>
        <TooltipContent side="top">
          <p>{absolute}</p>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}

function KpiCard({
  label,
  value,
  sub,
  icon: Icon,
  accent,
}: {
  label: string;
  value: React.ReactNode;
  sub?: string;
  icon: React.ElementType;
  accent: "blue" | "emerald" | "rose" | "amber";
}) {
  const accentMap = {
    blue: {
      icon: "text-blue-400",
      border: "border-blue-500/20",
      bg: "bg-blue-500/5",
      ring: "bg-blue-400",
    },
    emerald: {
      icon: "text-emerald-400",
      border: "border-emerald-500/20",
      bg: "bg-emerald-500/5",
      ring: "bg-emerald-400",
    },
    rose: {
      icon: "text-rose-400",
      border: "border-rose-500/20",
      bg: "bg-rose-500/5",
      ring: "bg-rose-400",
    },
    amber: {
      icon: "text-amber-400",
      border: "border-amber-500/20",
      bg: "bg-amber-500/5",
      ring: "bg-amber-400",
    },
  };
  const cls = accentMap[accent];

  return (
    <div
      className={`flex items-center gap-3 rounded-xl border ${cls.border} ${cls.bg} px-4 py-3.5`}
    >
      <div
        className={`flex size-9 shrink-0 items-center justify-center rounded-lg border ${cls.border} bg-background/60`}
      >
        <Icon className={`size-4 ${cls.icon}`} />
      </div>
      <div className="min-w-0">
        <p className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
          {label}
        </p>
        <p className="text-xl font-bold tabular-nums text-foreground leading-tight">
          {value}
        </p>
        {sub && (
          <p className="text-[11px] text-muted-foreground truncate">{sub}</p>
        )}
      </div>
    </div>
  );
}

const PIPELINE_STAGES = [
  "fetch",
  "clean",
  "extract",
  "enrich",
  "embed",
] as const;
type PipelineStage = (typeof PIPELINE_STAGES)[number];

const STAGE_META: Record<
  PipelineStage,
  { label: string; icon: React.ElementType; description: string }
> = {
  fetch: { label: "Fetch", icon: Wifi, description: "Raw article ingestion" },
  clean: {
    label: "Clean",
    icon: FileText,
    description: "Content normalization",
  },
  extract: {
    label: "Extract",
    icon: Zap,
    description: "IOC & entity extraction",
  },
  enrich: { label: "Enrich", icon: TrendingUp, description: "CVE enrichment" },
  embed: { label: "Embed", icon: Activity, description: "Vector embeddings" },
};

function PipelineMonitor({ jobs }: { jobs: IngestionJob[] }) {
  const stageStats = React.useMemo(() => {
    const stats: Record<
      PipelineStage,
      { running: number; completed: number; failed: number; total: number }
    > = {
      fetch: { running: 0, completed: 0, failed: 0, total: 0 },
      clean: { running: 0, completed: 0, failed: 0, total: 0 },
      extract: { running: 0, completed: 0, failed: 0, total: 0 },
      enrich: { running: 0, completed: 0, failed: 0, total: 0 },
      embed: { running: 0, completed: 0, failed: 0, total: 0 },
    };
    for (const job of jobs) {
      const stage = job.job_type as PipelineStage;
      if (!stats[stage]) continue;
      stats[stage].total++;
      if (job.status === "running") stats[stage].running++;
      else if (job.status === "completed") stats[stage].completed++;
      else if (job.status === "failed") stats[stage].failed++;
    }
    return stats;
  }, [jobs]);

  const totalJobs = jobs.length;
  const runningJobs = jobs.filter((j) => j.status === "running").length;
  const failedJobs = jobs.filter((j) => j.status === "failed").length;

  return (
    <Card className="border border-border shadow-sm">
      <CardHeader className="border-b border-border/70 pb-4 pt-4 px-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="flex size-7 items-center justify-center rounded-md border border-border bg-muted/40">
              <Activity className="size-3.5 text-muted-foreground" />
            </div>
            <div>
              <CardTitle className="text-sm font-semibold">
                Pipeline Monitor
              </CardTitle>
              <p className="text-[11px] text-muted-foreground mt-0.5">
                Live ingestion pipeline — last {totalJobs} jobs
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            {runningJobs > 0 && (
              <span className="inline-flex items-center gap-1.5 rounded-full border border-blue-500/30 bg-blue-500/10 px-2.5 py-1 text-[11px] font-medium text-blue-400">
                <span className="size-1.5 rounded-full bg-blue-400 animate-pulse" />
                {runningJobs} running
              </span>
            )}
            {failedJobs > 0 && (
              <span className="inline-flex items-center gap-1.5 rounded-full border border-rose-500/30 bg-rose-500/10 px-2.5 py-1 text-[11px] font-medium text-rose-400">
                <AlertTriangle className="size-3" />
                {failedJobs} failed
              </span>
            )}
          </div>
        </div>
      </CardHeader>
      <CardContent className="p-5">
        <div className="flex items-stretch gap-0 overflow-x-auto pb-1">
          {PIPELINE_STAGES.map((stage, idx) => {
            const meta = STAGE_META[stage];
            const stat = stageStats[stage];
            const Icon = meta.icon;
            const hasFailures = stat.failed > 0;
            const isRunning = stat.running > 0;
            const allGood =
              stat.total > 0 && stat.failed === 0 && stat.running === 0;
            const isEmpty = stat.total === 0;

            const cardBorder = hasFailures
              ? "border-rose-500/40 bg-rose-500/5"
              : isRunning
                ? "border-blue-500/40 bg-blue-500/5"
                : allGood
                  ? "border-emerald-500/30 bg-emerald-500/5"
                  : "border-border bg-muted/20";

            const iconCls = hasFailures
              ? "text-rose-400 border-rose-500/30 bg-rose-500/10"
              : isRunning
                ? "text-blue-400 border-blue-500/30 bg-blue-500/10"
                : allGood
                  ? "text-emerald-400 border-emerald-500/30 bg-emerald-500/10"
                  : "text-muted-foreground border-border bg-muted/40";

            return (
              <React.Fragment key={stage}>
                <div
                  className={`flex min-w-36 flex-1 flex-col gap-3 rounded-xl border p-4 ${cardBorder}`}
                >
                  <div className="flex items-center justify-between">
                    <div
                      className={`flex size-7 items-center justify-center rounded-md border ${iconCls}`}
                    >
                      <Icon className="size-3.5" />
                    </div>
                    {isRunning && (
                      <span className="size-2 rounded-full bg-blue-400 animate-pulse" />
                    )}
                    {hasFailures && !isRunning && (
                      <span className="size-2 rounded-full bg-rose-500" />
                    )}
                    {allGood && (
                      <CheckCircle2 className="size-3.5 text-emerald-400" />
                    )}
                  </div>
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-wider text-foreground">
                      {meta.label}
                    </p>
                    <p className="text-[10px] text-muted-foreground mt-0.5">
                      {meta.description}
                    </p>
                  </div>
                  {isEmpty ? (
                    <p className="text-[11px] text-muted-foreground/50">
                      No jobs yet
                    </p>
                  ) : (
                    <div className="space-y-1.5">
                      <div className="flex justify-between text-[10px]">
                        <span className="text-muted-foreground">Total</span>
                        <span className="font-medium tabular-nums">
                          {stat.total}
                        </span>
                      </div>
                      {stat.running > 0 && (
                        <div className="flex justify-between text-[10px]">
                          <span className="text-blue-400">Running</span>
                          <span className="font-medium tabular-nums text-blue-400">
                            {stat.running}
                          </span>
                        </div>
                      )}
                      {stat.completed > 0 && (
                        <div className="flex justify-between text-[10px]">
                          <span className="text-emerald-400">Done</span>
                          <span className="font-medium tabular-nums text-emerald-400">
                            {stat.completed}
                          </span>
                        </div>
                      )}
                      {stat.failed > 0 && (
                        <div className="flex justify-between text-[10px]">
                          <span className="text-rose-400">Failed</span>
                          <span className="font-medium tabular-nums text-rose-400">
                            {stat.failed}
                          </span>
                        </div>
                      )}
                      {stat.total > 0 && (
                        <Progress
                          value={
                            stat.total > 0
                              ? (stat.completed / stat.total) * 100
                              : 0
                          }
                          className="h-0.5 mt-1"
                        />
                      )}
                    </div>
                  )}
                </div>
                {idx < PIPELINE_STAGES.length - 1 && (
                  <div className="flex items-center px-1 shrink-0">
                    <ArrowRight className="size-3.5 text-muted-foreground/40" />
                  </div>
                )}
              </React.Fragment>
            );
          })}
        </div>
      </CardContent>
    </Card>
  );
}

function FieldLabel({
  htmlFor,
  label,
  required,
  hint,
}: {
  htmlFor?: string;
  label: string;
  required?: boolean;
  hint: string;
}) {
  return (
    <div className="flex items-center gap-1.5">
      <Label htmlFor={htmlFor} className="text-xs font-medium">
        {label}
        {required && <span className="ml-0.5 text-rose-400">*</span>}
      </Label>
      <TooltipProvider>
        <Tooltip>
          <TooltipTrigger asChild>
            <button
              type="button"
              className="inline-flex size-4 items-center justify-center rounded-full border border-border/70 bg-background/70 hover:bg-muted/60"
              aria-label={`${label} help`}
            >
              <CircleHelp className="size-3 text-muted-foreground" />
            </button>
          </TooltipTrigger>
          <TooltipContent side="top" className="max-w-xs">
            <p className="text-xs">{hint}</p>
          </TooltipContent>
        </Tooltip>
      </TooltipProvider>
    </div>
  );
}

function AddSourceSheet({
  onSubmit,
  isPending,
}: {
  onSubmit: (form: CTISourceCreate) => Promise<void>;
  isPending: boolean;
}) {
  const [open, setOpen] = React.useState(false);
  const [form, setForm] = React.useState<CTISourceCreate>(EMPTY_FORM);

  const isApiSubtypeMissing = form.source_type === "api" && !form.api_subtype;
  const requiredFieldCount = form.source_type === "api" ? 3 : 2;
  const completedRequiredFields =
    Number(form.name.trim().length > 0) +
    Number(form.url.trim().length > 0) +
    Number(form.source_type !== "api" || !!form.api_subtype);
  const completionPercent = Math.round(
    (completedRequiredFields / requiredFieldCount) * 100,
  );

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (isApiSubtypeMissing) {
      toast.error("API sources require a subtype (KEV or EPSS).");
      return;
    }
    await onSubmit(form);
    setForm(EMPTY_FORM);
    setOpen(false);
  };

  return (
    <Sheet open={open} onOpenChange={setOpen}>
      <SheetTrigger asChild>
        <Button size="sm" className="gap-1.5">
          <Plus className="size-4" />
          Add Source
        </Button>
      </SheetTrigger>
      <SheetContent side="right" className="flex w-full flex-col px-0 sm:max-w-xl">
        <SheetHeader className="border-b border-border/70 px-6 pb-5 pt-5">
          <div className="rounded-xl border border-sky-500/20 bg-gradient-to-br from-sky-500/10 via-background to-blue-500/5 p-4">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="flex min-w-0 items-start gap-3">
                <div className="flex size-9 shrink-0 items-center justify-center rounded-lg border border-sky-500/30 bg-sky-500/10">
                  <Database className="size-4 text-sky-400" />
                </div>
                <div>
                  <SheetTitle className="text-base">Register CTI Source</SheetTitle>
                  <SheetDescription className="mt-1 text-xs leading-relaxed text-muted-foreground">
                    Add a trusted feed, tune polling, and activate ingestion in one
                    guided setup flow.
                  </SheetDescription>
                </div>
              </div>
              <Badge
                variant="secondary"
                className="border-sky-500/30 bg-sky-500/10 text-sky-400"
              >
                Guided Setup
              </Badge>
            </div>

            <div className="mt-4 space-y-1.5">
              <div className="flex items-center justify-between text-[11px] text-muted-foreground">
                <span>Required fields completion</span>
                <span className="font-medium tabular-nums">
                  {completedRequiredFields}/{requiredFieldCount} ({completionPercent}
                  %)
                </span>
              </div>
              <Progress
                value={completionPercent}
                aria-label={`Form completion ${completionPercent}%`}
                className="h-1.5"
              />
            </div>
          </div>
        </SheetHeader>

        <form
          onSubmit={handleSubmit}
          className="flex flex-1 flex-col overflow-hidden"
        >
          <div className="flex-1 space-y-4 overflow-y-auto p-6">
            <Card className="border-sky-500/20 bg-sky-500/5">
              <CardHeader className="pb-3">
                <CardTitle className="text-sm font-semibold">
                  Source Identity
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="space-y-1.5">
                  <FieldLabel
                    htmlFor="sheet-source-name"
                    label="Display Name"
                    required
                    hint="Use a clear, recognizable name. This is what analysts see in dashboards and job logs."
                  />
                  <InputGroup>
                    <InputGroupAddon align="inline-start">
                      <FileText className="size-3.5 text-muted-foreground" />
                    </InputGroupAddon>
                    <InputGroupInput
                      id="sheet-source-name"
                      value={form.name}
                      onChange={(e) =>
                        setForm((p) => ({ ...p, name: e.target.value }))
                      }
                      placeholder="e.g. CISA KEV Feed"
                      required
                      autoComplete="off"
                    />
                  </InputGroup>
                </div>

                <div className="space-y-1.5">
                  <FieldLabel
                    htmlFor="sheet-source-url"
                    label="Feed URL"
                    required
                    hint="Provide the canonical feed endpoint. Prefer HTTPS and stable source URLs."
                  />
                  <InputGroup>
                    <InputGroupAddon align="inline-start">
                      <Globe className="size-3.5 text-muted-foreground" />
                    </InputGroupAddon>
                    <InputGroupInput
                      id="sheet-source-url"
                      type="url"
                      value={form.url}
                      onChange={(e) =>
                        setForm((p) => ({ ...p, url: e.target.value }))
                      }
                      placeholder="https://source.example/feed.xml"
                      required
                      autoComplete="off"
                    />
                  </InputGroup>
                </div>
              </CardContent>
            </Card>

            <Card className="border-violet-500/20 bg-violet-500/5">
              <CardHeader className="pb-3">
                <CardTitle className="text-sm font-semibold">
                  Ingestion Configuration
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <FieldLabel
                      label="Source Type"
                      hint="RSS pulls feed entries, API targets structured providers (KEV/EPSS), Manual is for controlled custom ingestion."
                    />
                    <Select
                      value={form.source_type}
                      onValueChange={(v) =>
                        setForm((p) => ({
                          ...p,
                          source_type: v as CTISourceCreate["source_type"],
                          api_subtype:
                            v === "api" ? (p.api_subtype ?? "kev") : null,
                        }))
                      }
                    >
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="rss">RSS Feed</SelectItem>
                        <SelectItem value="api">API Endpoint</SelectItem>
                        <SelectItem value="manual">Manual</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>

                  <div className="space-y-1.5">
                    <FieldLabel
                      label="API Subtype"
                      required={form.source_type === "api"}
                      hint="Required only when type is API. Select KEV for CISA KEV or EPSS for exploit probability scoring."
                    />
                    <Select
                      value={form.api_subtype ?? "none"}
                      onValueChange={(v) =>
                        setForm((p) => ({
                          ...p,
                          api_subtype:
                            v === "none" ? null : (v as "kev" | "epss"),
                        }))
                      }
                      disabled={form.source_type !== "api"}
                    >
                      <SelectTrigger>
                        <SelectValue placeholder="N/A" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="none">N/A</SelectItem>
                        <SelectItem value="kev">CISA KEV</SelectItem>
                        <SelectItem value="epss">EPSS Score</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                </div>

                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <FieldLabel
                      label="Trust Level"
                      hint="Trust level influences analyst confidence and can be used for prioritization and filtering."
                    />
                    <Select
                      value={form.trust_level}
                      onValueChange={(v) =>
                        setForm((p) => ({
                          ...p,
                          trust_level: v as "high" | "medium" | "low",
                        }))
                      }
                    >
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="high">High Trust</SelectItem>
                        <SelectItem value="medium">Medium Trust</SelectItem>
                        <SelectItem value="low">Low Trust</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>

                  <div className="space-y-1.5">
                    <FieldLabel
                      htmlFor="sheet-fetch-interval"
                      label="Fetch Interval (seconds)"
                      hint="Polling frequency for this source. Lower values fetch more often but increase load."
                    />
                    <Input
                      id="sheet-fetch-interval"
                      type="number"
                      min={60}
                      value={form.fetch_interval}
                      onChange={(e) =>
                        setForm((p) => ({
                          ...p,
                          fetch_interval: Number(e.target.value),
                        }))
                      }
                    />
                    <p className="text-[10px] text-muted-foreground">
                      Runs every {formatFetchInterval(form.fetch_interval ?? 3600)}
                    </p>
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-2 pt-0.5">
                  <Badge variant="outline">
                    Type: {form.source_type.toUpperCase()}
                  </Badge>
                  <Badge variant="outline">
                    Trust: {form.trust_level?.toUpperCase()}
                  </Badge>
                  <Badge variant="outline">
                    Interval: {formatFetchInterval(form.fetch_interval ?? 3600)}
                  </Badge>
                </div>

                {isApiSubtypeMissing && (
                  <Alert variant="destructive" className="py-2.5">
                    <AlertTriangle className="size-4" />
                    <AlertTitle className="text-xs">API subtype required</AlertTitle>
                    <AlertDescription className="text-[11px]">
                      Select either KEV or EPSS before submitting an API source.
                    </AlertDescription>
                  </Alert>
                )}
              </CardContent>
            </Card>

            <Card className="border-emerald-500/20 bg-emerald-500/5">
              <CardContent className="flex items-center justify-between px-4 py-3">
                <div className="space-y-0.5">
                  <p className="text-xs font-medium">Activate immediately</p>
                  <p className="text-[11px] text-muted-foreground">
                    Enabled sources can be queued by scheduler right after save.
                  </p>
                </div>
                <Switch
                  id="sheet-new-source-active"
                  checked={form.is_active}
                  onCheckedChange={(v) =>
                    setForm((p) => ({ ...p, is_active: v }))
                  }
                />
              </CardContent>
            </Card>
          </div>

          <SheetFooter className="border-t border-border/70 px-6 py-4 sm:justify-between">
            <div className="hidden items-center gap-2 text-[11px] text-muted-foreground sm:flex">
              <span className="font-medium tabular-nums">
                {completedRequiredFields}/{requiredFieldCount}
              </span>
              required fields ready
            </div>
            <Button
              type="button"
              variant="outline"
              onClick={() => setOpen(false)}
              className="sm:min-w-28"
            >
              Cancel
            </Button>
            <Button
              type="submit"
              disabled={
                isPending ||
                isApiSubtypeMissing ||
                !form.name.trim() ||
                !form.url.trim()
              }
              className="gap-1.5 sm:min-w-36"
            >
              <Plus className="size-4" />
              {isPending ? "Adding…" : "Add Source"}
            </Button>
          </SheetFooter>
        </form>
      </SheetContent>
    </Sheet>
  );
}

function JobStageBadge({ jobType }: { jobType: string }) {
  const stageColors: Record<string, string> = {
    fetch: "border-sky-500/30 bg-sky-500/10 text-sky-400",
    clean: "border-violet-500/30 bg-violet-500/10 text-violet-400",
    extract: "border-amber-500/30 bg-amber-500/10 text-amber-400",
    enrich: "border-emerald-500/30 bg-emerald-500/10 text-emerald-400",
    embed: "border-blue-500/30 bg-blue-500/10 text-blue-400",
  };
  const cls =
    stageColors[jobType] ?? "border-border bg-muted/60 text-muted-foreground";
  return (
    <span
      className={`inline-flex items-center rounded-md border px-2 py-0.5 text-[11px] font-medium uppercase ${cls}`}
    >
      {jobType}
    </span>
  );
}

function JobStatusBadge({ status }: { status: string }) {
  if (status === "completed") {
    return (
      <span className="inline-flex items-center gap-1 rounded-md border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-[11px] font-medium text-emerald-400">
        <CheckCircle2 className="size-3" />
        DONE
      </span>
    );
  }
  if (status === "running") {
    return (
      <span className="inline-flex items-center gap-1 rounded-md border border-blue-500/30 bg-blue-500/10 px-2 py-0.5 text-[11px] font-medium text-blue-400">
        <span className="size-1.5 rounded-full bg-blue-400 animate-pulse" />
        RUNNING
      </span>
    );
  }
  if (status === "failed") {
    return (
      <span className="inline-flex items-center gap-1 rounded-md border border-rose-500/30 bg-rose-500/10 px-2 py-0.5 text-[11px] font-medium text-rose-400">
        <X className="size-3" />
        FAILED
      </span>
    );
  }
  return (
    <span className="inline-flex items-center rounded-md border border-border bg-muted/60 px-2 py-0.5 text-[11px] font-medium text-muted-foreground uppercase">
      {status}
    </span>
  );
}

// ── Main Page ──────────────────────────────────────────────────

export default function CTIAdminPage() {
  const sourcesQuery = useSources({});
  const jobsQuery = useJobsWithLimit(undefined, 100);
  const createSource = useCreateSource();
  const deleteSource = useDeleteSource();
  const bulkDeleteSources = useBulkDeleteSources();
  const bulkActivateSources = useBulkActivateSources();
  const triggerIngestion = useTriggerIngestion();

  const [query, setQuery] = React.useState("");
  const [statusFilter, setStatusFilter] = React.useState<StatusFilter>("all");
  const [sourceTypeFilter, setSourceTypeFilter] =
    React.useState<SourceTypeFilter>("all");
  const [trustFilter, setTrustFilter] = React.useState<TrustFilter>("all");
  const [jobQuery, setJobQuery] = React.useState("");
  const [jobStatusFilter, setJobStatusFilter] =
    React.useState<JobStatusFilter>("all");
  const [jobTypeFilter, setJobTypeFilter] =
    React.useState<JobTypeFilter>("all");
  const [jobSourceFilter, setJobSourceFilter] = React.useState("all");

  const sources = React.useMemo(
    () => sourcesQuery.data ?? [],
    [sourcesQuery.data],
  );
  const jobs = React.useMemo(() => jobsQuery.data ?? [], [jobsQuery.data]);

  const sourceNameById = React.useMemo(
    () => new Map(sources.map((s) => [s.id, s.name])),
    [sources],
  );

  const filteredSources = React.useMemo(
    () =>
      filterSources(sources, {
        query,
        status: statusFilter,
        sourceType: sourceTypeFilter,
        trust: trustFilter,
      }),
    [query, sourceTypeFilter, sources, statusFilter, trustFilter],
  );

  const filteredJobs = React.useMemo(
    () =>
      filterJobs(jobs, {
        query: jobQuery,
        status: jobStatusFilter,
        jobType: jobTypeFilter,
        sourceId: jobSourceFilter,
        sourceNameById,
      }),
    [
      jobQuery,
      jobSourceFilter,
      jobStatusFilter,
      jobTypeFilter,
      jobs,
      sourceNameById,
    ],
  );

  const activeCount = sources.filter((s) => s.is_active).length;
  const inactiveCount = sources.length - activeCount;
  const recentFailedJobs = jobs.filter((j) => j.status === "failed").length;
  const hasActiveFilters =
    query.trim().length > 0 ||
    statusFilter !== "all" ||
    sourceTypeFilter !== "all" ||
    trustFilter !== "all";
  const hasActiveJobFilters =
    jobQuery.trim().length > 0 ||
    jobStatusFilter !== "all" ||
    jobTypeFilter !== "all" ||
    jobSourceFilter !== "all";

  const clearSourceFilters = () => {
    setQuery("");
    setStatusFilter("all");
    setSourceTypeFilter("all");
    setTrustFilter("all");
  };

  const clearJobFilters = () => {
    setJobQuery("");
    setJobStatusFilter("all");
    setJobTypeFilter("all");
    setJobSourceFilter("all");
  };

  const onCreateSource = async (form: CTISourceCreate) => {
    const created = await createSource.mutateAsync(form);
    toast.success(`Source "${created.name}" registered`, {
      description: "It has been added to the ingestion queue.",
    });
  };

  const onIngest = React.useCallback(
    async (sourceId?: string) => {
      const result = await triggerIngestion.mutateAsync({ sourceId });
      toast.success(`Pipeline dispatched`, {
        description: `${result.enqueued_sources} source(s) queued for ingestion`,
      });
      await Promise.all([sourcesQuery.refetch(), jobsQuery.refetch()]);
    },
    [jobsQuery, sourcesQuery, triggerIngestion],
  );

  const sourceColumns = React.useMemo<DataTableColumn<CTISource>[]>(
    () => [
      {
        key: "identity",
        header: "Source",
        cell: (source) => (
          <div className="flex items-center gap-3 min-w-48">
            <div className="relative shrink-0">
              <div className="flex size-8 items-center justify-center rounded-lg border border-border bg-muted/40">
                {source.source_type === "rss" ? (
                  <Rss className="size-3.5 text-sky-400" />
                ) : source.source_type === "api" ? (
                  <Globe className="size-3.5 text-violet-400" />
                ) : (
                  <Database className="size-3.5 text-muted-foreground" />
                )}
              </div>
              <span
                className={`absolute -right-0.5 -bottom-0.5 size-2 rounded-full border border-background ${source.is_active ? "bg-emerald-400" : "bg-muted-foreground/40"}`}
              />
            </div>
            <div className="min-w-0">
              <p className="truncate text-xs font-semibold text-foreground">
                {source.name}
              </p>
              <p className="truncate text-[11px] text-muted-foreground font-mono">
                {source.url}
              </p>
            </div>
          </div>
        ),
      },
      {
        key: "type",
        header: "Type",
        hiddenBelow: "sm",
        cell: (source) => <SourceTypeBadge source={source} />,
      },
      {
        key: "trust",
        header: "Trust",
        hiddenBelow: "md",
        cell: (source) => <TrustBadge level={source.trust_level} />,
      },
      {
        key: "last_fetched",
        header: "Last Fetch",
        hiddenBelow: "lg",
        cell: (source) => <FetchHealthCell source={source} />,
      },
      {
        key: "interval",
        header: "Interval",
        hiddenBelow: "xl",
        cell: (source) => (
          <div className="flex items-center gap-1 text-xs text-muted-foreground">
            <Clock className="size-3 shrink-0" />
            {formatFetchInterval(source.fetch_interval)}
          </div>
        ),
      },
      {
        key: "status",
        header: "Status",
        cell: (source) => (
          <div className="flex items-center gap-1.5">
            {source.is_active ? (
              <>
                <span className="size-1.5 rounded-full bg-emerald-400" />
                <span className="text-[11px] font-medium text-emerald-400">
                  Live
                </span>
              </>
            ) : (
              <>
                <span className="size-1.5 rounded-full bg-muted-foreground/40" />
                <span className="text-[11px] font-medium text-muted-foreground">
                  Paused
                </span>
              </>
            )}
          </div>
        ),
      },
      {
        key: "actions",
        header: "",
        headerClassName: "w-20",
        className: "w-20",
        cell: (source) => (
          <div className="flex items-center justify-end gap-1">
            <TooltipProvider>
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button
                    type="button"
                    size="icon"
                    variant="ghost"
                    className="size-7 text-muted-foreground hover:text-foreground hover:bg-muted"
                    onClick={() => onIngest(source.id)}
                    disabled={triggerIngestion.isPending}
                  >
                    <Play className="size-3.5" />
                    <span className="sr-only">Run ingestion</span>
                  </Button>
                </TooltipTrigger>
                <TooltipContent>Run ingestion now</TooltipContent>
              </Tooltip>
            </TooltipProvider>

            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button
                  type="button"
                  size="icon"
                  variant="ghost"
                  className="size-7 text-muted-foreground hover:text-foreground hover:bg-muted"
                >
                  <MoreHorizontal className="size-3.5" />
                  <span className="sr-only">More actions</span>
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-40">
                <DropdownMenuItem
                  onClick={() => onIngest(source.id)}
                  disabled={triggerIngestion.isPending}
                >
                  <Play className="size-3.5 mr-2" />
                  Run Now
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuItem
                  onClick={() =>
                    deleteSource.mutate(source.id, {
                      onSuccess: () =>
                        toast.success(`"${source.name}" removed`),
                    })
                  }
                  disabled={deleteSource.isPending}
                  className="text-destructive focus:text-destructive focus:bg-destructive/10"
                >
                  <Trash2 className="size-3.5 mr-2" />
                  Delete
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        ),
      },
    ],
    [deleteSource, onIngest, triggerIngestion.isPending],
  );

  const jobColumns = React.useMemo<DataTableColumn<IngestionJob>[]>(
    () => [
      {
        key: "created_at",
        header: "Job",
        cell: (job) => (
          <div className="min-w-36">
            <p className="text-xs font-medium tabular-nums">
              {formatRelativeTime(job.started_at ?? job.created_at)}
            </p>
            <p className="font-mono text-[10px] text-muted-foreground/60 mt-0.5">
              {job.id.slice(0, 8)}…
            </p>
          </div>
        ),
      },
      {
        key: "job_type",
        header: "Stage",
        hiddenBelow: "sm",
        cell: (job) => <JobStageBadge jobType={job.job_type} />,
      },
      {
        key: "source",
        header: "Source",
        hiddenBelow: "md",
        cell: (job) => (
          <span className="inline-block max-w-40 truncate text-xs text-muted-foreground">
            {job.source_id
              ? (sourceNameById.get(job.source_id) ?? "Unknown")
              : "All sources"}
          </span>
        ),
      },
      {
        key: "status",
        header: "Status",
        cell: (job) => <JobStatusBadge status={job.status} />,
      },
      {
        key: "progress",
        header: "Articles",
        hiddenBelow: "lg",
        cell: (job) => (
          <div className="space-y-0.5">
            <div className="flex items-center gap-3 text-[11px] text-muted-foreground">
              <span className="tabular-nums">
                <span className="text-emerald-400 font-medium">
                  {job.articles_fetched}
                </span>{" "}
                fetched
              </span>
              <span className="tabular-nums">
                <span className="text-blue-400 font-medium">
                  {job.articles_processed}
                </span>{" "}
                processed
              </span>
              {job.articles_failed > 0 && (
                <span className="tabular-nums">
                  <span className="text-rose-400 font-medium">
                    {job.articles_failed}
                  </span>{" "}
                  failed
                </span>
              )}
            </div>
          </div>
        ),
      },
      {
        key: "duration",
        header: "Duration",
        hiddenBelow: "xl",
        cell: (job) => (
          <span className="text-xs tabular-nums text-muted-foreground font-mono">
            {formatDuration(job.started_at, job.completed_at)}
          </span>
        ),
      },
      {
        key: "error",
        header: "Error",
        hiddenBelow: "xl",
        cell: (job) =>
          job.error_message ? (
            <TooltipProvider>
              <Tooltip>
                <TooltipTrigger asChild>
                  <span className="inline-block max-w-48 truncate text-[11px] text-rose-400 cursor-default">
                    {job.error_message}
                  </span>
                </TooltipTrigger>
                <TooltipContent className="max-w-xs">
                  <p className="text-xs">{job.error_message}</p>
                </TooltipContent>
              </Tooltip>
            </TooltipProvider>
          ) : (
            <span className="text-[11px] text-muted-foreground/40">—</span>
          ),
      },
    ],
    [sourceNameById],
  );

  return (
    <div className="mx-auto flex w-full max-w-300 flex-col gap-6">
      {/* ── Page Header ─────────────────────────────────────── */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <Shield className="size-4 text-muted-foreground" />
            <h1 className="text-base font-semibold text-foreground">
              CTI Intelligence Sources
            </h1>
          </div>
          <p className="mt-0.5 text-xs text-muted-foreground">
            Manage threat intelligence ingestion sources and monitor the
            enrichment pipeline
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button
            type="button"
            size="sm"
            variant="outline"
            onClick={() =>
              Promise.all([sourcesQuery.refetch(), jobsQuery.refetch()])
            }
            disabled={sourcesQuery.isFetching || jobsQuery.isFetching}
          >
            <RefreshCcw
              className={`size-3.5 ${sourcesQuery.isFetching || jobsQuery.isFetching ? "animate-spin" : ""}`}
            />
            Refresh
          </Button>
          <Button
            type="button"
            size="sm"
            variant="outline"
            onClick={() => onIngest()}
            disabled={
              triggerIngestion.isPending ||
              sources.filter((s) => s.is_active).length === 0
            }
          >
            <Play className="size-3.5" />
            Run Due Sources
          </Button>
          <AddSourceSheet
            onSubmit={onCreateSource}
            isPending={createSource.isPending}
          />
        </div>
      </div>

      {/* ── KPI Strip ───────────────────────────────────────── */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <KpiCard
          label="Total Sources"
          value={sourcesQuery.isLoading ? "…" : sources.length}
          sub="configured feeds"
          icon={Database}
          accent="blue"
        />
        <KpiCard
          label="Active"
          value={sourcesQuery.isLoading ? "…" : activeCount}
          sub={`${inactiveCount} paused`}
          icon={Wifi}
          accent="emerald"
        />
        <KpiCard
          label="Failed Jobs"
          value={jobsQuery.isLoading ? "…" : recentFailedJobs}
          sub="in last 100 jobs"
          icon={recentFailedJobs > 0 ? WifiOff : CheckCircle2}
          accent={recentFailedJobs > 0 ? "rose" : "emerald"}
        />
        <KpiCard
          label="Total Jobs"
          value={jobsQuery.isLoading ? "…" : jobs.length}
          sub="pipeline executions"
          icon={Activity}
          accent="amber"
        />
      </div>

      {/* ── Sources Error Alert ──────────────────────────────── */}
      {sourcesQuery.isError && (
        <Alert variant="destructive">
          <AlertTriangle className="size-4" />
          <AlertTitle>Unable to fetch CTI sources</AlertTitle>
          <AlertDescription>
            Verify backend status, then retry.
          </AlertDescription>
          <AlertAction>
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={() => sourcesQuery.refetch()}
            >
              Retry
            </Button>
          </AlertAction>
        </Alert>
      )}

      {/* ── Sources Table Card ───────────────────────────────── */}
      <Card className="border border-border shadow-sm">
        <CardHeader className="border-b border-border/70 pb-4 pt-4 px-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <div className="flex size-7 items-center justify-center rounded-md border border-border bg-muted/40">
                <Database className="size-3.5 text-muted-foreground" />
              </div>
              <div>
                <CardTitle className="text-sm font-semibold">
                  Ingestion Sources
                </CardTitle>
                <p className="text-[11px] text-muted-foreground mt-0.5">
                  {filteredSources.length} of {sources.length} source(s) shown
                </p>
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Tabs
                value={statusFilter}
                onValueChange={(v) => setStatusFilter(v as StatusFilter)}
              >
                <TabsList className="h-7">
                  <TabsTrigger value="all" className="text-[11px] px-2.5 h-5">
                    All{" "}
                    <span className="ml-1 tabular-nums opacity-60">
                      {sources.length}
                    </span>
                  </TabsTrigger>
                  <TabsTrigger
                    value="active"
                    className="text-[11px] px-2.5 h-5"
                  >
                    <span className="mr-1 size-1.5 rounded-full bg-emerald-400" />
                    Live{" "}
                    <span className="ml-1 tabular-nums opacity-60">
                      {activeCount}
                    </span>
                  </TabsTrigger>
                  <TabsTrigger
                    value="inactive"
                    className="text-[11px] px-2.5 h-5"
                  >
                    Paused{" "}
                    <span className="ml-1 tabular-nums opacity-60">
                      {inactiveCount}
                    </span>
                  </TabsTrigger>
                </TabsList>
              </Tabs>
            </div>
          </div>
        </CardHeader>

        <div className="flex flex-wrap items-center gap-2 border-b border-border/50 px-5 py-3">
          <InputGroup className="min-w-52 flex-1">
            <InputGroupAddon align="inline-start">
              <Search className="size-3.5 text-muted-foreground" />
            </InputGroupAddon>
            <InputGroupInput
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search by name or URL…"
              aria-label="Search CTI sources"
              className="text-xs"
            />
          </InputGroup>

          <Select
            value={sourceTypeFilter}
            onValueChange={(v) => setSourceTypeFilter(v as SourceTypeFilter)}
          >
            <SelectTrigger
              className="h-8 w-32 text-xs"
              aria-label="Filter by type"
            >
              <SelectValue placeholder="Type" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Types</SelectItem>
              <SelectItem value="rss">RSS</SelectItem>
              <SelectItem value="api">API</SelectItem>
              <SelectItem value="manual">Manual</SelectItem>
            </SelectContent>
          </Select>

          <Select
            value={trustFilter}
            onValueChange={(v) => setTrustFilter(v as TrustFilter)}
          >
            <SelectTrigger
              className="h-8 w-32 text-xs"
              aria-label="Filter by trust"
            >
              <SelectValue placeholder="Trust" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Trust</SelectItem>
              <SelectItem value="high">High</SelectItem>
              <SelectItem value="medium">Medium</SelectItem>
              <SelectItem value="low">Low</SelectItem>
            </SelectContent>
          </Select>

          {hasActiveFilters && (
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={clearSourceFilters}
              className="h-8 gap-1 text-xs text-muted-foreground"
            >
              <X className="size-3.5" />
              Clear
            </Button>
          )}
        </div>

        <DataTable
          data={filteredSources}
          columns={sourceColumns}
          getRowId={(row) => row.id}
          isLoading={sourcesQuery.isLoading}
          emptyMessage={
            hasActiveFilters
              ? "No sources match the active filters."
              : "No CTI sources configured yet. Add one to get started."
          }
          initialPageSize={10}
          pageSizeOptions={[5, 10, 25, 50]}
          renderBulkActions={(selectedRows, clearSelection) => (
            <>
              <Button
                type="button"
                size="sm"
                variant="outline"
                disabled={
                  bulkActivateSources.isPending || bulkDeleteSources.isPending
                }
                onClick={async () => {
                  const result = await bulkActivateSources.mutateAsync({
                    sourceIds: selectedRows.map((r) => r.id),
                    isActive: true,
                  });
                  toast.success(result.message);
                  clearSelection();
                }}
              >
                <Wifi className="size-3.5 mr-1.5" />
                Activate
              </Button>
              <Button
                type="button"
                size="sm"
                variant="outline"
                disabled={
                  bulkActivateSources.isPending || bulkDeleteSources.isPending
                }
                onClick={async () => {
                  const result = await bulkActivateSources.mutateAsync({
                    sourceIds: selectedRows.map((r) => r.id),
                    isActive: false,
                  });
                  toast.success(result.message);
                  clearSelection();
                }}
              >
                <WifiOff className="size-3.5 mr-1.5" />
                Pause
              </Button>
              <Button
                type="button"
                size="sm"
                variant="destructive"
                disabled={
                  bulkDeleteSources.isPending || bulkActivateSources.isPending
                }
                onClick={async () => {
                  const result = await bulkDeleteSources.mutateAsync(
                    selectedRows.map((r) => r.id),
                  );
                  toast.success(result.message);
                  clearSelection();
                }}
              >
                <Trash2 className="size-3.5 mr-1.5" />
                Delete Selected
              </Button>
            </>
          )}
        />
      </Card>

      {/* ── Pipeline Monitor ─────────────────────────────────── */}
      <PipelineMonitor jobs={jobs} />

      {/* ── Jobs Error Alert ─────────────────────────────────── */}
      {jobsQuery.isError && (
        <Alert variant="destructive">
          <AlertTriangle className="size-4" />
          <AlertTitle>Unable to fetch ingestion jobs</AlertTitle>
          <AlertDescription>
            Verify <code className="text-[11px]">/api/v1/cti/jobs</code> is
            available, then retry.
          </AlertDescription>
          <AlertAction>
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={() => jobsQuery.refetch()}
            >
              Retry
            </Button>
          </AlertAction>
        </Alert>
      )}

      {/* ── Job Log Card ─────────────────────────────────────── */}
      <Card className="border border-border shadow-sm">
        <CardHeader className="border-b border-border/70 pb-4 pt-4 px-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <div className="flex size-7 items-center justify-center rounded-md border border-border bg-muted/40">
                <Settings2 className="size-3.5 text-muted-foreground" />
              </div>
              <div>
                <CardTitle className="text-sm font-semibold">
                  Ingestion Job Log
                </CardTitle>
                <p className="text-[11px] text-muted-foreground mt-0.5">
                  {filteredJobs.length} of {jobs.length} job(s) shown — last 100
                  executions
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              {hasActiveJobFilters && (
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={clearJobFilters}
                  className="h-7 gap-1 text-xs text-muted-foreground"
                >
                  <X className="size-3" />
                  Clear filters
                </Button>
              )}
            </div>
          </div>
        </CardHeader>

        <div className="flex flex-wrap items-center gap-2 border-b border-border/50 px-5 py-3">
          <InputGroup className="min-w-52 flex-1">
            <InputGroupAddon align="inline-start">
              <Search className="size-3.5 text-muted-foreground" />
            </InputGroupAddon>
            <InputGroupInput
              value={jobQuery}
              onChange={(e) => setJobQuery(e.target.value)}
              placeholder="Search by job ID, source, or error…"
              aria-label="Search ingestion jobs"
              className="text-xs"
            />
          </InputGroup>

          <Select
            value={jobStatusFilter}
            onValueChange={(v) => setJobStatusFilter(v as JobStatusFilter)}
          >
            <SelectTrigger
              className="h-8 w-32 text-xs"
              aria-label="Filter by job status"
            >
              <SelectValue placeholder="Status" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Status</SelectItem>
              <SelectItem value="running">Running</SelectItem>
              <SelectItem value="completed">Completed</SelectItem>
              <SelectItem value="failed">Failed</SelectItem>
            </SelectContent>
          </Select>

          <Select
            value={jobTypeFilter}
            onValueChange={(v) => setJobTypeFilter(v as JobTypeFilter)}
          >
            <SelectTrigger
              className="h-8 w-32 text-xs"
              aria-label="Filter by stage"
            >
              <SelectValue placeholder="Stage" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Stages</SelectItem>
              <SelectItem value="fetch">Fetch</SelectItem>
              <SelectItem value="clean">Clean</SelectItem>
              <SelectItem value="extract">Extract</SelectItem>
              <SelectItem value="enrich">Enrich</SelectItem>
              <SelectItem value="embed">Embed</SelectItem>
            </SelectContent>
          </Select>

          <Select value={jobSourceFilter} onValueChange={setJobSourceFilter}>
            <SelectTrigger
              className="h-8 w-36 text-xs"
              aria-label="Filter by source"
            >
              <SelectValue placeholder="Source" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Sources</SelectItem>
              {sources.map((source) => (
                <SelectItem key={source.id} value={source.id}>
                  {source.name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <DataTable
          data={filteredJobs}
          columns={jobColumns}
          getRowId={(row) => row.id}
          isLoading={jobsQuery.isLoading}
          emptyMessage="No ingestion jobs found for the current filters."
          initialPageSize={10}
          pageSizeOptions={[5, 10, 25, 50, 100]}
        />
      </Card>
    </div>
  );
}
