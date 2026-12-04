"use client";

import * as React from "react";
import { formatDistanceToNow } from "date-fns";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Clock,
  Loader2,
  RefreshCw,
  XCircle,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

import { usePipelineHealth, useReprocessArticles } from "../hooks";

const STATUS_COLORS: Record<string, string> = {
  raw: "bg-slate-400",
  cleaned: "bg-amber-400",
  enriched: "bg-blue-400",
  cve_enriched: "bg-indigo-400",
  embedded: "bg-emerald-400",
  failed: "bg-red-500",
};

const STATUS_LABELS: Record<string, string> = {
  raw: "Raw",
  cleaned: "Cleaned",
  enriched: "Enriched",
  cve_enriched: "CVE Enriched",
  embedded: "Embedded",
  failed: "Failed",
};

export function PipelineMonitor() {
  const { data, isLoading, isError } = usePipelineHealth();
  const reprocess = useReprocessArticles();

  if (isLoading) {
    return (
      <Card className="border border-border shadow-sm">
        <CardContent className="flex items-center justify-center p-8">
          <Loader2 className="size-5 animate-spin text-muted-foreground" />
        </CardContent>
      </Card>
    );
  }

  if (isError || !data) {
    return (
      <Card className="border border-border shadow-sm">
        <CardContent className="flex flex-col items-center gap-2 p-8 text-muted-foreground">
          <AlertTriangle className="size-6 text-destructive" />
          <p className="text-sm">Failed to load pipeline health.</p>
        </CardContent>
      </Card>
    );
  }

  const { article_statuses: s } = data;
  const totalArticles =
    s.raw + s.cleaned + s.enriched + s.cve_enriched + s.embedded + s.failed;
  const stuckCount = s.cleaned + s.enriched + s.cve_enriched;

  return (
    <Card className="border border-border shadow-sm">
      <CardHeader className="border-b border-border/70 pb-3">
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="flex items-center gap-2 text-sm">
              <Activity className="size-4" />
              Pipeline Health
            </CardTitle>
            <CardDescription>
              Article processing status and ingestion job health
            </CardDescription>
          </div>
          {s.failed > 0 && (
            <Button
              variant="outline"
              size="sm"
              onClick={() => reprocess.mutate("failed")}
              disabled={reprocess.isPending}
            >
              {reprocess.isPending ? (
                <Loader2 className="mr-1.5 size-3.5 animate-spin" />
              ) : (
                <RefreshCw className="mr-1.5 size-3.5" />
              )}
              Reprocess Failed ({s.failed})
            </Button>
          )}
        </div>
      </CardHeader>

      <CardContent className="pt-4">
        {/* Article Status Bar */}
        <div className="mb-4">
          <p className="mb-2 text-xs font-medium text-muted-foreground">
            Article Status Breakdown ({totalArticles} total)
          </p>
          {totalArticles > 0 ? (
            <div className="flex h-4 w-full overflow-hidden rounded-full bg-muted">
              {(
                Object.entries(s) as [string, number][]
              ).map(([status, count]) =>
                count > 0 ? (
                  <div
                    key={status}
                    className={`${STATUS_COLORS[status] ?? "bg-gray-400"} transition-all`}
                    style={{ width: `${(count / totalArticles) * 100}%` }}
                    title={`${STATUS_LABELS[status] ?? status}: ${count}`}
                  />
                ) : null,
              )}
            </div>
          ) : (
            <p className="text-xs text-muted-foreground">No articles yet</p>
          )}

          {/* Legend */}
          <div className="mt-2 flex flex-wrap gap-3">
            {(
              Object.entries(s) as [string, number][]
            ).map(([status, count]) => (
              <div key={status} className="flex items-center gap-1.5 text-xs">
                <span
                  className={`inline-block size-2.5 rounded-full ${STATUS_COLORS[status] ?? "bg-gray-400"}`}
                />
                <span className="text-muted-foreground">
                  {STATUS_LABELS[status] ?? status}:
                </span>
                <span className="font-medium">{count}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Job Health & Alerts */}
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <div className="rounded-lg border p-3">
            <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
              <Clock className="size-3.5" />
              Pending
            </div>
            <p className="mt-1 text-lg font-semibold">{data.jobs_pending}</p>
          </div>

          <div className="rounded-lg border p-3">
            <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
              <Loader2 className="size-3.5" />
              Running
            </div>
            <p className="mt-1 text-lg font-semibold">{data.jobs_running}</p>
          </div>

          <div className="rounded-lg border p-3">
            <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
              <CheckCircle2 className="size-3.5 text-emerald-500" />
              Completed (24h)
            </div>
            <p className="mt-1 text-lg font-semibold">
              {data.jobs_completed_24h}
            </p>
          </div>

          <div className="rounded-lg border p-3">
            <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
              <XCircle className="size-3.5 text-red-500" />
              Failed (24h)
            </div>
            <p className="mt-1 text-lg font-semibold text-red-500">
              {data.jobs_failed_24h}
            </p>
          </div>
        </div>

        {/* Alerts */}
        <div className="mt-3 flex flex-wrap gap-2">
          {stuckCount > 0 && (
            <Badge
              variant="outline"
              className="bg-amber-500/10 text-amber-600 border-amber-500/30 text-xs"
            >
              <AlertTriangle className="mr-1 size-3" />
              {stuckCount} article(s) in intermediate status
            </Badge>
          )}
          {s.failed > 0 && (
            <Badge
              variant="outline"
              className="bg-red-500/10 text-red-500 border-red-500/30 text-xs"
            >
              <XCircle className="mr-1 size-3" />
              {s.failed} failed article(s)
            </Badge>
          )}
          {data.last_ingestion_at && (
            <Badge
              variant="outline"
              className="text-xs text-muted-foreground"
            >
              Last ingestion:{" "}
              {formatDistanceToNow(new Date(data.last_ingestion_at), {
                addSuffix: true,
              })}
            </Badge>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
