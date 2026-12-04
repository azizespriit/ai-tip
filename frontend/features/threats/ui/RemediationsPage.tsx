"use client";

import * as React from "react";
import Link from "next/link";
import { format } from "date-fns";
import { motion, AnimatePresence } from "motion/react";
import {
  AlertTriangle,
  BarChart3,
  FileText,
  Info,
  Loader2,
  Search,
  ShieldAlert,
  ShieldCheck,
  Target,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import { ScrollArea } from "@/components/ui/scroll-area";
import { DataTableEmptyState } from "@/shared/ui/data-table";
import {
  ease,
  fadeIn,
  pageTransition,
  pageVariants,
  slideInDown,
  slideInLeft,
  tableRowVariants,
} from "@/lib/motion";

import { useRemediations, useScoreBatch } from "../hooks";
import type { ScoreBreakdown, ThreatScoreWithMatches } from "../types";

export function RemediationsPage() {
  const [searchInput, setSearchInput] = React.useState("");
  const [needsReviewFilter, setNeedsReviewFilter] = React.useState<string>("all");
  const [page, setPage] = React.useState(1);

  const query = useRemediations({
    page,
    page_size: 20,
    search: searchInput || undefined,
    needs_review:
      needsReviewFilter === "all"
        ? undefined
        : needsReviewFilter === "true",
  });

  const items = React.useMemo(() => query.data?.items ?? [], [query.data?.items]);
  const total = query.data?.total ?? 0;
  const pages = query.data?.pages ?? 1;
  const remediationArticleIds = React.useMemo(
    () => items.map((item) => item.article_id),
    [items],
  );
  const scoreBatch = useScoreBatch(remediationArticleIds);
  const scoreByArticleId = React.useMemo(() => {
    const map = new Map<string, ThreatScoreWithMatches>();
    for (const detail of scoreBatch.data?.items ?? []) {
      map.set(detail.score.article_id, detail);
    }
    return map;
  }, [scoreBatch.data?.items]);

  const scoringStats = React.useMemo(() => {
    let scored = 0;
    let avgRelevance = 0;
    let avgRisk = 0;
    for (const item of items) {
      const detail = scoreByArticleId.get(item.article_id);
      if (!detail) continue;
      scored += 1;
      avgRelevance += detail.score.relevance_score;
      avgRisk += detail.score.risk_score;
    }
    return {
      scored,
      coverage: items.length > 0 ? (scored / items.length) * 100 : 0,
      avgRelevance: scored > 0 ? avgRelevance / scored : 0,
      avgRisk: scored > 0 ? avgRisk / scored : 0,
    };
  }, [items, scoreByArticleId]);

  return (
    <motion.div
      variants={pageVariants}
      initial="initial"
      animate="animate"
      exit="exit"
      transition={pageTransition}
      className="flex flex-col gap-6"
    >
      <motion.div
        variants={slideInDown}
        initial="initial"
        animate="animate"
        className="flex items-start justify-between"
      >
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Remediations</h1>
          <p className="text-sm text-muted-foreground">
            LLM-generated remediation strategies with HIPAA, NIST, ISO 27001, CIS, and D3FEND compliance mapping.
          </p>
        </div>
      </motion.div>

      <motion.div
        variants={slideInLeft}
        initial="initial"
        animate="animate"
        transition={{ ...ease, delay: 0.08 }}
      >
        <Card className="border border-border shadow-sm">
          <CardHeader className="border-b border-border/70 pb-3">
            <CardTitle className="text-sm">Filters</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-wrap items-end gap-3 pt-4">
            <div className="relative min-w-80 flex-1">
              <Search className="absolute left-2.5 top-2.5 size-4 text-muted-foreground" />
              <Input
                placeholder="Search by article title..."
                className="pl-8"
                value={searchInput}
                onChange={(e) => {
                  setSearchInput(e.target.value);
                  setPage(1);
                }}
              />
            </div>
            <Select
              value={needsReviewFilter}
              onValueChange={(v) => {
                setNeedsReviewFilter(v);
                setPage(1);
              }}
            >
              <SelectTrigger className="w-52">
                <SelectValue placeholder="Needs review" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All items</SelectItem>
                <SelectItem value="true">Needs review only</SelectItem>
                <SelectItem value="false">Reviewed/clean only</SelectItem>
              </SelectContent>
            </Select>
          </CardContent>
        </Card>
      </motion.div>

      <motion.div variants={fadeIn} initial="initial" animate="animate">
        <Card className="border border-border shadow-sm">
          <CardHeader className="border-b border-border/70 pb-3">
            <CardTitle className="flex items-center gap-2 text-sm">
              <BarChart3 className="size-4" />
              Scoring Snapshot
            </CardTitle>
            <CardDescription>
              Per-remediation article scoring loaded from `/scoring/batch`.
            </CardDescription>
          </CardHeader>
          <CardContent className="grid gap-4 pt-4 sm:grid-cols-3">
            <div className="space-y-1">
              <p className="text-xs text-muted-foreground">Coverage</p>
              <p className="text-xl font-semibold tabular-nums">
                {scoringStats.coverage.toFixed(0)}%
              </p>
              <Progress value={scoringStats.coverage} className="h-1.5" />
            </div>
            <div className="space-y-1">
              <p className="text-xs text-muted-foreground">Avg Relevance</p>
              <p className="text-xl font-semibold tabular-nums text-blue-500">
                {scoringStats.avgRelevance.toFixed(1)}
              </p>
              <Progress
                value={scoringStats.avgRelevance}
                className="h-1.5 [&>div]:bg-blue-500"
              />
            </div>
            <div className="space-y-1">
              <p className="text-xs text-muted-foreground">Avg Risk</p>
              <p className="text-xl font-semibold tabular-nums text-rose-500">
                {scoringStats.avgRisk.toFixed(1)}
              </p>
              <Progress
                value={scoringStats.avgRisk}
                className="h-1.5 [&>div]:bg-rose-500"
              />
              {scoreBatch.isFetching && (
                <Badge variant="outline" className="text-[10px]">
                  Syncing scores...
                </Badge>
              )}
            </div>
          </CardContent>
        </Card>
      </motion.div>

      <motion.div variants={fadeIn} initial="initial" animate="animate">
        <Card className="border border-border shadow-sm">
          <CardHeader className="border-b border-border/70">
            <CardTitle className="text-sm">Remediation List</CardTitle>
            <CardDescription>{total} remediation(s) found</CardDescription>
          </CardHeader>
          <CardContent className="p-0">
            <AnimatePresence mode="wait">
              {query.isLoading ? (
                <motion.div
                  key="loading"
                  variants={fadeIn}
                  initial="initial"
                  animate="animate"
                  exit="exit"
                  className="flex items-center justify-center p-12"
                >
                  <Loader2 className="size-6 animate-spin text-muted-foreground" />
                </motion.div>
              ) : query.isError ? (
                <motion.div
                  key="error"
                  variants={fadeIn}
                  initial="initial"
                  animate="animate"
                  exit="exit"
                  className="flex flex-col items-center gap-2 p-12 text-center text-muted-foreground"
                >
                  <AlertTriangle className="size-8 text-destructive" />
                  <p className="text-sm">Failed to load remediations.</p>
                </motion.div>
              ) : !items.length ? (
                <motion.div key="empty" variants={fadeIn} initial="initial" animate="animate" exit="exit">
                  <DataTableEmptyState
                    badgeLabel="Remediation Guidance"
                    title="No remediations found"
                    description="No remediation guidance matches your filters yet. Generate one from a threat detail page."
                    actionLabel="Open Threat Radar"
                    actionHref="/dashboard/threats"
                    actionIcon={Target}
                    className="p-5 md:p-6"
                  />
                </motion.div>
              ) : (
                <motion.div key="table" variants={fadeIn} initial="initial" animate="animate" exit="exit">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Article</TableHead>
                        <TableHead className="w-32">Severity</TableHead>
                        <TableHead className="w-44">Threat Score</TableHead>
                        <TableHead className="w-28">Confidence</TableHead>
                        <TableHead className="w-32">Status</TableHead>
                        <TableHead className="w-32">Updated</TableHead>
                        <TableHead className="w-24" />
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {items.map((item, i) => {
                        const scoreDetail = scoreByArticleId.get(item.article_id);
                        const scoreBreakdown = scoreDetail?.score
                          .score_breakdown as ScoreBreakdown | undefined;
                        return (
                          <motion.tr
                            key={item.id}
                            variants={tableRowVariants}
                            initial="initial"
                            animate="animate"
                            transition={{ ...ease, delay: i * 0.03 }}
                            className="group border-b border-border/60 transition-colors hover:bg-accent/30"
                          >
                          <TableCell className="py-3">
                            <div className="max-w-xl truncate text-sm font-medium">{item.article_title}</div>
                            <a
                              href={item.article_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="text-[11px] text-muted-foreground hover:underline"
                            >
                              Source link
                            </a>
                          </TableCell>
                          <TableCell className="py-3">
                            <Badge
                              variant="outline"
                              className={`uppercase text-[10px] ${
                                item.severity_label === "critical"
                                  ? "border-red-500/40 bg-red-500/10 text-red-400"
                                  : item.severity_label === "high"
                                    ? "border-orange-500/40 bg-orange-500/10 text-orange-400"
                                    : item.severity_label === "medium"
                                      ? "border-amber-500/40 bg-amber-500/10 text-amber-400"
                                      : "border-border"
                              }`}
                            >
                              {item.severity_label ?? "unknown"}
                            </Badge>
                          </TableCell>
                          <TableCell className="py-3">
                            {scoreDetail ? (
                              <div className="space-y-2">
                                <div className="space-y-1">
                                  <div className="flex items-center justify-between text-[10px]">
                                    <span className="text-muted-foreground">Rel</span>
                                    <span className="tabular-nums">
                                      {scoreDetail.score.relevance_score.toFixed(1)}
                                    </span>
                                  </div>
                                  <Progress
                                    value={scoreDetail.score.relevance_score}
                                    className="h-1.5 [&>div]:bg-blue-500"
                                  />
                                </div>
                                <div className="space-y-1">
                                  <div className="flex items-center justify-between text-[10px]">
                                    <span className="text-muted-foreground">Risk</span>
                                    <span className="tabular-nums">
                                      {scoreDetail.score.risk_score.toFixed(1)}
                                    </span>
                                  </div>
                                  <Progress
                                    value={scoreDetail.score.risk_score}
                                    className="h-1.5 [&>div]:bg-rose-500"
                                  />
                                </div>
                                <Popover>
                                  <PopoverTrigger asChild>
                                    <Button
                                      variant="outline"
                                      size="sm"
                                      className="h-6 gap-1 text-[10px]"
                                    >
                                      <Info className="size-3" />
                                      Details
                                    </Button>
                                  </PopoverTrigger>
                                  <PopoverContent align="start" className="w-80 p-0">
                                    <div className="border-b border-border/70 px-3 py-2">
                                      <p className="text-xs font-semibold">
                                        Deterministic score breakdown
                                      </p>
                                    </div>
                                    <ScrollArea className="h-56 p-3">
                                      <div className="space-y-2">
                                        {Object.entries(scoreBreakdown?.relevance?.components ?? {}).map(
                                          ([name, component]) => (
                                            <div
                                              key={`rel-${name}`}
                                              className="rounded border border-border/70 p-2"
                                            >
                                              <p className="text-[11px] font-medium">
                                                Relevance • {name}
                                              </p>
                                              <p className="text-[10px] text-muted-foreground">
                                                {component.points.toFixed(1)} /{" "}
                                                {component.max_points.toFixed(1)} • {component.reason}
                                              </p>
                                            </div>
                                          ),
                                        )}
                                        {Object.entries(scoreBreakdown?.risk?.components ?? {}).map(
                                          ([name, component]) => (
                                            <div
                                              key={`risk-${name}`}
                                              className="rounded border border-border/70 p-2"
                                            >
                                              <p className="text-[11px] font-medium">
                                                Risk • {name}
                                              </p>
                                              <p className="text-[10px] text-muted-foreground">
                                                {component.points.toFixed(1)} /{" "}
                                                {component.max_points.toFixed(1)} • {component.reason}
                                              </p>
                                            </div>
                                          ),
                                        )}
                                      </div>
                                    </ScrollArea>
                                  </PopoverContent>
                                </Popover>
                              </div>
                            ) : scoreBatch.isFetching ? (
                              <Loader2 className="size-4 animate-spin text-muted-foreground" />
                            ) : (
                              <Badge variant="outline" className="text-[10px] text-muted-foreground">
                                Pending
                              </Badge>
                            )}
                          </TableCell>
                          <TableCell className="py-3">
                            {item.confidence != null ? (
                              <div className="flex items-center gap-2">
                                <Progress
                                  value={item.confidence * 100}
                                  className={`h-1.5 w-16 ${
                                    item.confidence >= 0.7
                                      ? "[&>div]:bg-emerald-500"
                                      : item.confidence >= 0.5
                                        ? "[&>div]:bg-amber-500"
                                        : "[&>div]:bg-red-500"
                                  }`}
                                />
                                <span className="text-xs text-muted-foreground">
                                  {(item.confidence * 100).toFixed(0)}%
                                </span>
                              </div>
                            ) : (
                              <span className="text-xs text-muted-foreground">—</span>
                            )}
                          </TableCell>
                          <TableCell className="py-3">
                            {item.needs_review ? (
                              <Badge variant="outline" className="gap-1 border-amber-500/40 bg-amber-500/10 text-amber-400">
                                <ShieldAlert className="size-3" />
                                Needs Review
                              </Badge>
                            ) : (
                              <Badge variant="outline" className="gap-1 border-emerald-500/40 bg-emerald-500/10 text-emerald-400">
                                <ShieldCheck className="size-3" />
                                OK
                              </Badge>
                            )}
                          </TableCell>
                          <TableCell className="py-3 text-xs text-muted-foreground">
                            {format(new Date(item.updated_at), "MMM d, yyyy")}
                          </TableCell>
                          <TableCell className="py-3">
                            <Button asChild variant="ghost" size="sm">
                              <Link href={`/dashboard/threats/${item.article_id}`}>
                                <FileText className="mr-1.5 size-4" />
                                Open
                              </Link>
                            </Button>
                          </TableCell>
                          </motion.tr>
                        );
                      })}
                    </TableBody>
                  </Table>
                </motion.div>
              )}
            </AnimatePresence>
          </CardContent>
        </Card>
      </motion.div>

      {pages > 1 && (
        <div className="flex items-center justify-between">
          <p className="text-xs text-muted-foreground">
            Page {page} of {pages}
          </p>
          <div className="flex items-center gap-2">
            <Button
              size="sm"
              variant="outline"
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
            >
              Previous
            </Button>
            <Button
              size="sm"
              variant="outline"
              disabled={page >= pages}
              onClick={() => setPage((p) => Math.min(pages, p + 1))}
            >
              Next
            </Button>
          </div>
        </div>
      )}
    </motion.div>
  );
}
