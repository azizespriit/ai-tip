"use client";

import * as React from "react";
import { motion, AnimatePresence } from "motion/react";
import Link from "next/link";
import {
  AlertTriangle,
  TrendingUp,
  Shield,
  Activity,
  Zap,
  Clock,
  ChevronRight,
  RefreshCw,
  CheckCircle2,
  XCircle,
  Loader2,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import {
  cardVariants,
  listItemVariants,
  staggerContainer,
  staggerContainerFast,
  fadeIn,
  slideInUp,
  ease,
  easeSlow,
  badgeVariants,
} from "@/lib/motion";
import { useDashboardStats, usePipelineHealth, useDashboardDistribution } from "../hooks";
import { useArticles } from "@/features/threats/hooks";
import type { ArticleListItem } from "@/features/threats/types";

// ── helpers ───────────────────────────────────────────────────────────────

function severityColor(label: string | null) {
  switch (label) {
    case "critical": return "bg-red-500/10 text-red-400 border-red-500/20";
    case "high":     return "bg-orange-500/10 text-orange-400 border-orange-500/20";
    case "medium":   return "bg-yellow-500/10 text-yellow-400 border-yellow-500/20";
    case "low":      return "bg-blue-500/10 text-blue-400 border-blue-500/20";
    default:         return "bg-muted text-muted-foreground border-border";
  }
}

function severityDot(label: string | null) {
  switch (label) {
    case "critical": return "bg-red-500";
    case "high":     return "bg-orange-500";
    case "medium":   return "bg-yellow-500";
    case "low":      return "bg-blue-500";
    default:         return "bg-muted-foreground";
  }
}

function pipelineStatusIcon(label: string) {
  if (label === "running") return <Loader2 className="h-3.5 w-3.5 animate-spin text-blue-400" />;
  if (label === "completed") return <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />;
  if (label === "failed") return <XCircle className="h-3.5 w-3.5 text-red-400" />;
  return <Clock className="h-3.5 w-3.5 text-muted-foreground" />;
}

function formatTimeAgo(isoString: string | null): string {
  if (!isoString) return "never";
  const diff = Date.now() - new Date(isoString).getTime();
  const mins = Math.floor(diff / 60_000);
  if (mins < 1) return "just now";
  if (mins < 60) return `${mins}m ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `${hrs}h ago`;
  return `${Math.floor(hrs / 24)}d ago`;
}

// ── Sub-components ────────────────────────────────────────────────────────

function ThreatFeedItem({ item, index }: { item: ArticleListItem; index: number }) {
  return (
    <motion.div
      variants={listItemVariants}
      transition={{ ...ease, delay: index * 0.04 }}
      whileHover={{ x: 3 }}
    >
      <Link
        href={`/dashboard/threats/${item.id}`}
        className="flex items-start gap-3 rounded-lg p-2.5 hover:bg-muted/40 transition-colors group"
      >
        <div className="mt-1 shrink-0">
          <motion.div
            className={`h-2 w-2 rounded-full ${severityDot(item.severity_label)}`}
            animate={item.severity_label === "critical" ? { scale: [1, 1.4, 1] } : {}}
            transition={{ duration: 1.5, repeat: Infinity }}
          />
        </div>
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-medium leading-snug text-foreground group-hover:text-primary transition-colors">
            {item.title}
          </p>
          <div className="mt-1 flex items-center gap-2">
            {item.severity_label && (
              <span className={`inline-flex items-center rounded-md border px-1.5 py-0 text-[10px] font-semibold uppercase tracking-wide ${severityColor(item.severity_label)}`}>
                {item.severity_label}
              </span>
            )}
            {item.source_name && (
              <span className="text-[11px] text-muted-foreground truncate">{item.source_name}</span>
            )}
            <span className="ml-auto text-[11px] text-muted-foreground shrink-0">
              {formatTimeAgo(item.published_at)}
            </span>
          </div>
        </div>
        <ChevronRight className="h-3.5 w-3.5 text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity shrink-0 mt-1.5" />
      </Link>
    </motion.div>
  );
}

function StatPill({
  label,
  value,
  color,
  index,
}: {
  label: string;
  value: number;
  color: string;
  index: number;
}) {
  return (
    <motion.div
      variants={cardVariants}
      transition={{ ...ease, delay: index * 0.06 }}
      whileHover="hover"
      className="flex flex-col items-center gap-0.5 rounded-xl border bg-card px-3 py-2.5 text-center"
    >
      <motion.span
        className={`text-xl font-bold tabular-nums ${color}`}
        initial={{ opacity: 0, scale: 0.5 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ type: "spring", stiffness: 400, damping: 20, delay: 0.15 + index * 0.06 }}
      >
        {value}
      </motion.span>
      <span className="text-[11px] text-muted-foreground font-medium uppercase tracking-wide">{label}</span>
    </motion.div>
  );
}

function PipelineBar({
  label,
  value,
  total,
  color,
}: {
  label: string;
  value: number;
  total: number;
  color: string;
}) {
  const pct = total > 0 ? (value / total) * 100 : 0;
  return (
    <div className="flex items-center gap-2">
      <span className="w-20 shrink-0 text-[11px] text-muted-foreground">{label}</span>
      <div className="relative h-1.5 flex-1 overflow-hidden rounded-full bg-muted">
        <motion.div
          className={`absolute inset-y-0 left-0 rounded-full ${color}`}
          initial={{ width: 0 }}
          animate={{ width: `${pct}%` }}
          transition={{ duration: 0.7, ease: [0.22, 1, 0.36, 1], delay: 0.1 }}
        />
      </div>
      <span className="w-7 text-right text-[11px] tabular-nums text-muted-foreground">{value}</span>
    </div>
  );
}

// ── Main component ────────────────────────────────────────────────────────

export function ThreatSummaryModule() {
  const { data: stats, isLoading: statsLoading, refetch: refetchStats } = useDashboardStats();
  const { data: pipeline, isLoading: pipelineLoading } = usePipelineHealth();
  const { data: dist } = useDashboardDistribution();

  const { data: recentThreats, isLoading: threatsLoading } = useArticles({ page: 1, page_size: 6 });

  const criticalAndHigh = recentThreats?.items.filter(
    (i) => i.severity_label === "critical" || i.severity_label === "high"
  ) ?? [];

  const totalArticles = (dist?.critical ?? 0) + (dist?.high ?? 0) + (dist?.medium ?? 0) + (dist?.low ?? 0);

  const pipelineStatuses = pipeline ? pipeline.article_statuses : null;
  const pipelineTotal = pipelineStatuses
    ? Object.values(pipelineStatuses).reduce((a, b) => a + b, 0)
    : 0;

  const [lastRefreshed, setLastRefreshed] = React.useState(new Date());
  const handleRefresh = () => {
    refetchStats();
    setLastRefreshed(new Date());
  };

  return (
    <motion.div
      variants={staggerContainerSlow}
      initial="initial"
      animate="animate"
      className="grid grid-cols-1 gap-4 xl:grid-cols-3"
    >
      {/* ── Left: Threat Feed ──────────────────────────────── */}
      <motion.div variants={slideInUp} transition={easeSlow} className="xl:col-span-2">
        <Card className="overflow-hidden border-border/60 bg-card/80 backdrop-blur-sm h-full">
          <CardHeader className="pb-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <motion.div
                  animate={{ rotate: [0, 15, -15, 0] }}
                  transition={{ duration: 2, repeat: Infinity, repeatDelay: 4 }}
                >
                  <Zap className="h-4 w-4 text-orange-400" />
                </motion.div>
                <CardTitle className="text-sm font-semibold">Live Intelligence Feed</CardTitle>
                {(stats?.articles_last_24h ?? 0) > 0 && (
                  <motion.span
                    initial={{ opacity: 0, scale: 0 }}
                    animate={{ opacity: 1, scale: 1 }}
                    transition={{ type: "spring", stiffness: 400, damping: 20, delay: 0.4 }}
                    className="flex h-5 items-center rounded-full bg-primary/10 px-2 text-[10px] font-semibold text-primary"
                  >
                    +{stats?.articles_last_24h} today
                  </motion.span>
                )}
              </div>
              <Button
                variant="ghost"
                size="icon"
                className="h-7 w-7"
                onClick={handleRefresh}
              >
                <motion.div
                  whileTap={{ rotate: 360 }}
                  transition={{ duration: 0.5 }}
                >
                  <RefreshCw className="h-3.5 w-3.5" />
                </motion.div>
              </Button>
            </div>
          </CardHeader>

          <CardContent className="pb-4">
            {/* Severity pill strip */}
            <motion.div
              variants={staggerContainer}
              initial="initial"
              animate="animate"
              className="mb-4 grid grid-cols-4 gap-2"
            >
              <StatPill label="Critical" value={dist?.critical ?? 0} color="text-red-400" index={0} />
              <StatPill label="High" value={dist?.high ?? 0} color="text-orange-400" index={1} />
              <StatPill label="Medium" value={dist?.medium ?? 0} color="text-yellow-400" index={2} />
              <StatPill label="Low" value={dist?.low ?? 0} color="text-blue-400" index={3} />
            </motion.div>

            <Separator className="mb-3" />

            {/* Live threat list */}
            <AnimatePresence mode="wait">
              {threatsLoading ? (
                <motion.div
                  key="loading"
                  variants={fadeIn}
                  initial="initial"
                  animate="animate"
                  exit="exit"
                  className="flex items-center justify-center py-8"
                >
                  <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
                </motion.div>
              ) : criticalAndHigh.length === 0 ? (
                <motion.div
                  key="empty"
                  variants={fadeIn}
                  initial="initial"
                  animate="animate"
                  exit="exit"
                  className="flex flex-col items-center justify-center gap-2 py-8 text-center"
                >
                  <Shield className="h-8 w-8 text-emerald-400" />
                  <p className="text-sm text-muted-foreground">No critical or high threats detected</p>
                </motion.div>
              ) : (
                <motion.div
                  key="list"
                  variants={staggerContainerFast}
                  initial="initial"
                  animate="animate"
                  className="space-y-0.5"
                >
                  {criticalAndHigh.map((item, i) => (
                    <ThreatFeedItem key={item.id} item={item} index={i} />
                  ))}
                </motion.div>
              )}
            </AnimatePresence>

            {/* View all link */}
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.5 }}
              className="mt-3 pt-2 border-t"
            >
              <Link
                href="/dashboard/threats"
                className="flex items-center gap-1 text-xs text-muted-foreground hover:text-primary transition-colors"
              >
                <span>View all {stats?.total_articles ?? 0} threats</span>
                <ChevronRight className="h-3 w-3" />
              </Link>
            </motion.div>
          </CardContent>
        </Card>
      </motion.div>

      {/* ── Right: Pipeline Health ─────────────────────────── */}
      <motion.div variants={slideInUp} transition={{ ...easeSlow, delay: 0.1 }}>
        <Card className="overflow-hidden border-border/60 bg-card/80 backdrop-blur-sm h-full">
          <CardHeader className="pb-3">
            <div className="flex items-center gap-2">
              <motion.div
                animate={{ scale: [1, 1.15, 1] }}
                transition={{ duration: 1.8, repeat: Infinity, repeatDelay: 3 }}
              >
                <Activity className="h-4 w-4 text-blue-400" />
              </motion.div>
              <CardTitle className="text-sm font-semibold">Pipeline Health</CardTitle>
              {!pipelineLoading && pipeline && (
                <motion.div
                  className={`h-1.5 w-1.5 rounded-full shrink-0 ${
                    pipeline.jobs_failed_24h > 0 ? "bg-red-400" : "bg-emerald-400"
                  }`}
                  animate={{ scale: [1, 1.4, 1] }}
                  transition={{ duration: 1.5, repeat: Infinity }}
                />
              )}
            </div>
          </CardHeader>

          <CardContent className="space-y-4 pb-4">
            {/* Job counters */}
            <AnimatePresence mode="wait">
              {pipelineLoading ? (
                <motion.div
                  key="pl"
                  variants={fadeIn}
                  initial="initial"
                  animate="animate"
                  exit="exit"
                  className="flex justify-center py-4"
                >
                  <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" />
                </motion.div>
              ) : pipeline ? (
                <motion.div
                  key="pdata"
                  variants={staggerContainer}
                  initial="initial"
                  animate="animate"
                  className="grid grid-cols-2 gap-2"
                >
                  {[
                    { label: "Running", value: pipeline.jobs_running, color: "text-blue-400" },
                    { label: "Pending", value: pipeline.jobs_pending, color: "text-yellow-400" },
                    { label: "Done 24h", value: pipeline.jobs_completed_24h, color: "text-emerald-400" },
                    { label: "Failed 24h", value: pipeline.jobs_failed_24h, color: "text-red-400" },
                  ].map((item, i) => (
                    <motion.div
                      key={item.label}
                      variants={cardVariants}
                      transition={{ ...ease, delay: i * 0.07 }}
                      className="rounded-lg border bg-muted/30 px-3 py-2 text-center"
                    >
                      <motion.div
                        className={`text-lg font-bold tabular-nums ${item.color}`}
                        initial={{ opacity: 0, scale: 0.4 }}
                        animate={{ opacity: 1, scale: 1 }}
                        transition={{ type: "spring", stiffness: 400, damping: 20, delay: 0.2 + i * 0.07 }}
                      >
                        {item.value}
                      </motion.div>
                      <div className="text-[10px] text-muted-foreground">{item.label}</div>
                    </motion.div>
                  ))}
                </motion.div>
              ) : null}
            </AnimatePresence>

            {/* Article status bars */}
            {pipelineStatuses && pipelineTotal > 0 && (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: 0.4 }}
                className="space-y-2"
              >
                <p className="text-[11px] font-medium text-muted-foreground uppercase tracking-wide">
                  Article Status
                </p>
                <div className="space-y-1.5">
                  <PipelineBar label="Embedded" value={pipelineStatuses.embedded} total={pipelineTotal} color="bg-emerald-500" />
                  <PipelineBar label="CVE Enriched" value={pipelineStatuses.cve_enriched} total={pipelineTotal} color="bg-teal-500" />
                  <PipelineBar label="Enriched" value={pipelineStatuses.enriched} total={pipelineTotal} color="bg-blue-500" />
                  <PipelineBar label="Cleaned" value={pipelineStatuses.cleaned} total={pipelineTotal} color="bg-yellow-500" />
                  <PipelineBar label="Failed" value={pipelineStatuses.failed} total={pipelineTotal} color="bg-red-500" />
                </div>
              </motion.div>
            )}

            <Separator />

            {/* Quick stats */}
            <motion.div
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.5 }}
              className="space-y-1.5"
            >
              {[
                {
                  icon: <TrendingUp className="h-3.5 w-3.5 text-muted-foreground" />,
                  label: "Total IOCs",
                  value: stats?.total_iocs?.toLocaleString() ?? "—",
                },
                {
                  icon: <AlertTriangle className="h-3.5 w-3.5 text-muted-foreground" />,
                  label: "Open Tickets",
                  value: stats?.total_tickets?.toLocaleString() ?? "—",
                },
                {
                  icon: <Clock className="h-3.5 w-3.5 text-muted-foreground" />,
                  label: "Last Ingestion",
                  value: formatTimeAgo(pipeline?.last_ingestion_at ?? null),
                },
              ].map((row, i) => (
                <motion.div
                  key={row.label}
                  className="flex items-center justify-between gap-2"
                  initial={{ opacity: 0, x: -8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.55 + i * 0.05 }}
                >
                  <div className="flex items-center gap-1.5 text-[11px] text-muted-foreground">
                    {row.icon}
                    {row.label}
                  </div>
                  <span className="text-[11px] font-semibold tabular-nums text-foreground">
                    {statsLoading ? "…" : row.value}
                  </span>
                </motion.div>
              ))}
            </motion.div>

            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.7 }}
              className="pt-1 text-[10px] text-muted-foreground text-right"
            >
              Updated {formatTimeAgo(lastRefreshed.toISOString())}
            </motion.div>
          </CardContent>
        </Card>
      </motion.div>
    </motion.div>
  );
}

// staggerContainerSlow export needed locally
const staggerContainerSlow = {
  animate: {
    transition: {
      staggerChildren: 0.1,
      delayChildren: 0.1,
    },
  },
};
