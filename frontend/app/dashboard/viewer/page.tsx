"use client";

import Link from "next/link";
import { AlertTriangle, FileText, Loader2, ShieldAlert } from "lucide-react";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

import {
  useDashboardStats,
  useDashboardDistribution,
} from "@/features/dashboard/hooks";

const SEVERITY_CONFIG = [
  {
    key: "critical",
    label: "Critical",
    color: "text-red-500",
    bg: "bg-red-500/10",
  },
  {
    key: "high",
    label: "High",
    color: "text-orange-500",
    bg: "bg-orange-500/10",
  },
  {
    key: "medium",
    label: "Medium",
    color: "text-amber-500",
    bg: "bg-amber-500/10",
  },
  {
    key: "low",
    label: "Low",
    color: "text-emerald-500",
    bg: "bg-emerald-500/10",
  },
] as const;

export default function ViewerDashboardPage() {
  const { data: stats, isLoading, isError } = useDashboardStats();
  const { data: distribution } = useDashboardDistribution();

  return (
    <div className="mx-auto flex w-full max-w-[1200px] flex-col gap-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Viewer Dashboard</h1>
        <p className="text-sm text-muted-foreground">
          Read-only overview of the threat landscape and platform activity.
        </p>
      </div>

      {/* Stat overview */}
      {isLoading ? (
        <div className="flex items-center justify-center p-12">
          <Loader2 className="size-6 animate-spin text-muted-foreground" />
        </div>
      ) : isError ? (
        <Card className="border border-border shadow-sm">
          <CardContent className="flex items-center gap-2 p-6 text-sm text-muted-foreground">
            <AlertTriangle className="size-4 text-destructive" />
            Dashboard stats not yet available.
          </CardContent>
        </Card>
      ) : stats ? (
        <div className="grid gap-4 md:grid-cols-3">
          <Card className="border border-border shadow-sm">
            <CardContent className="flex items-center gap-4 p-4">
              <div className="rounded-md bg-blue-500/10 p-2">
                <FileText className="size-5 text-blue-500" />
              </div>
              <div>
                <p className="text-2xl font-bold">{stats.total_articles}</p>
                <p className="text-xs text-muted-foreground">Total Articles</p>
                <p className="text-xs text-muted-foreground/70">
                  {stats.articles_last_24h} in last 24h
                </p>
              </div>
            </CardContent>
          </Card>

          <Card className="border border-border shadow-sm">
            <CardContent className="flex items-center gap-4 p-4">
              <div className="rounded-md bg-red-500/10 p-2">
                <ShieldAlert className="size-5 text-red-500" />
              </div>
              <div>
                <p className="text-2xl font-bold">{stats.critical_threats}</p>
                <p className="text-xs text-muted-foreground">
                  Critical Threats
                </p>
                <p className="text-xs text-muted-foreground/70">
                  {stats.high_threats} high
                </p>
              </div>
            </CardContent>
          </Card>

          <Card className="border border-border shadow-sm">
            <CardContent className="flex items-center gap-4 p-4">
              <div className="rounded-md bg-purple-500/10 p-2">
                <ShieldAlert className="size-5 text-purple-500" />
              </div>
              <div>
                <p className="text-2xl font-bold">{stats.total_iocs}</p>
                <p className="text-xs text-muted-foreground">Total IOCs</p>
              </div>
            </CardContent>
          </Card>
        </div>
      ) : null}

      {/* Severity Distribution */}
      {distribution && (
        <Card className="border border-border shadow-sm">
          <CardHeader className="border-b border-border/70">
            <CardTitle className="text-sm">Severity Distribution</CardTitle>
            <CardDescription>
              Read-only view of threat severity levels.
            </CardDescription>
          </CardHeader>
          <CardContent className="pt-4">
            <div className="grid gap-3 md:grid-cols-4">
              {SEVERITY_CONFIG.map((s) => {
                const count = distribution[s.key];
                return (
                  <div
                    key={s.key}
                    className={`rounded-lg border border-border p-3 ${s.bg}`}
                  >
                    <p className={`text-2xl font-bold ${s.color}`}>{count}</p>
                    <p className="text-xs font-medium text-muted-foreground">
                      {s.label}
                    </p>
                  </div>
                );
              })}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Quick Link */}
      <Link href="/dashboard/threats">
        <Card className="border border-border shadow-sm transition-colors hover:border-foreground/20">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">Threat Radar</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-xs text-muted-foreground">
              Browse CTI articles and threat intelligence reports.
            </p>
          </CardContent>
        </Card>
      </Link>
    </div>
  );
}
