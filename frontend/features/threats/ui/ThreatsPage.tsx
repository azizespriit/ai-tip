"use client";

import * as React from "react";
import Link from "next/link";
import { format } from "date-fns";
import { motion } from "motion/react";
import {
  AlertTriangle,
  ChevronRight,
  ExternalLink,
  Filter,
  Layers,
  CalendarDays,
  Search,
  ShieldAlert,
  ShieldCheck,
  Loader2,
  Network,
  Database,
} from "lucide-react";
import {
  pageVariants,
  pageTransition,
  cardVariants,
  staggerContainer,
  staggerContainerFast,
  tableRowVariants,
  fadeIn,
  slideInDown,
  slideInLeft,
  ease,
  easeSlow,
} from "@/lib/motion";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  Pagination,
  PaginationContent,
  PaginationEllipsis,
  PaginationItem,
  PaginationLink,
  PaginationNext,
  PaginationPrevious,
} from "@/components/ui/pagination";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { DataTableEmptyState } from "@/shared/ui/data-table";

import { useArticles, useSeverityDistribution, useSources } from "../hooks";
import type { ArticleFilters, ArticleListItem, SeverityLabel } from "../types";

// ── Severity helpers ─────────────────────────────────────────

const SEVERITY_CONFIG: Record<
  SeverityLabel,
  { color: string; icon: React.ElementType; bg: string }
> = {
  critical: {
    color: "text-red-500",
    icon: ShieldAlert,
    bg: "bg-red-500/10 border-red-500/30",
  },
  high: {
    color: "text-orange-500",
    icon: AlertTriangle,
    bg: "bg-orange-500/10 border-orange-500/30",
  },
  medium: {
    color: "text-yellow-500",
    icon: AlertTriangle,
    bg: "bg-yellow-500/10 border-yellow-500/30",
  },
  low: {
    color: "text-emerald-500",
    icon: ShieldCheck,
    bg: "bg-emerald-500/10 border-emerald-500/30",
  },
};

function SeverityBadge({ severity }: { severity: SeverityLabel }) {
  const cfg = SEVERITY_CONFIG[severity] ?? SEVERITY_CONFIG.low;
  const Icon = cfg.icon;
  return (
    <Badge
      variant="outline"
      className={`${cfg.bg} ${cfg.color} gap-1 text-xs font-semibold uppercase`}
    >
      <Icon className="size-3" />
      {severity}
    </Badge>
  );
}

// ── Distribution Cards ───────────────────────────────────────

function DistributionCards() {
  const { data, isLoading } = useSeverityDistribution();

  const cards: { label: SeverityLabel; value: number }[] = [
    { label: "critical", value: data?.critical ?? 0 },
    { label: "high", value: data?.high ?? 0 },
    { label: "medium", value: data?.medium ?? 0 },
    { label: "low", value: data?.low ?? 0 },
  ];

  return (
    <motion.div
      variants={staggerContainer}
      initial="initial"
      animate="animate"
      className="grid grid-cols-2 gap-3 sm:grid-cols-4"
    >
      {cards.map(({ label, value }, i) => {
        const cfg = SEVERITY_CONFIG[label];
        const Icon = cfg.icon;
        return (
          <motion.div
            key={label}
            variants={cardVariants}
            whileHover="hover"
            transition={{ ...ease, delay: i * 0.07 }}
          >
            <Card className={`border ${cfg.bg} shadow-sm`}>
              <CardContent className="flex items-center gap-3 p-4">
                <div
                  className={`grid size-10 shrink-0 place-items-center rounded-lg ${cfg.bg}`}
                >
                  <Icon className={`size-5 ${cfg.color}`} />
                </div>
                <div>
                  {isLoading ? (
                    <Skeleton className="h-7 w-10" />
                  ) : (
                    <motion.p
                      className={`text-2xl font-bold ${cfg.color}`}
                      initial={{ opacity: 0, scale: 0.5 }}
                      animate={{ opacity: 1, scale: 1 }}
                      transition={{
                        type: "spring",
                        stiffness: 400,
                        damping: 20,
                        delay: 0.2 + i * 0.07,
                      }}
                    >
                      {value}
                    </motion.p>
                  )}
                  <p className="text-xs capitalize text-muted-foreground">
                    {label}
                  </p>
                </div>
              </CardContent>
            </Card>
          </motion.div>
        );
      })}
    </motion.div>
  );
}

// ── Status Badge ─────────────────────────────────────────────

function StatusBadge({ status }: { status: string }) {
  const variant =
    status === "embedded"
      ? "default"
      : status === "failed" || status === "rejected"
        ? "destructive"
        : "secondary";
  return (
    <Badge variant={variant} className="text-xs">
      {status}
    </Badge>
  );
}

function TrustBadge({ trust }: { trust: string | null }) {
  if (!trust) {
    return (
      <Badge variant="outline" className="text-[10px] text-muted-foreground">
        Unknown
      </Badge>
    );
  }

  const styles: Record<string, string> = {
    high: "border-emerald-500/30 bg-emerald-500/10 text-emerald-500",
    medium: "border-amber-500/30 bg-amber-500/10 text-amber-500",
    low: "border-red-500/30 bg-red-500/10 text-red-500",
  };

  return (
    <Badge
      variant="outline"
      className={`text-[10px] uppercase ${styles[trust] ?? "text-muted-foreground"}`}
    >
      {trust}
    </Badge>
  );
}

type GroupByKey = "none" | "source" | "status" | "severity" | "source_type";
type PaginationToken = number | "ellipsis";

function buildPaginationTokens(
  page: number,
  totalPages: number,
): PaginationToken[] {
  if (totalPages <= 7) {
    return Array.from({ length: totalPages }, (_, index) => index + 1);
  }

  if (page <= 4) {
    return [1, 2, 3, 4, 5, "ellipsis", totalPages];
  }

  if (page >= totalPages - 3) {
    return [
      1,
      "ellipsis",
      totalPages - 4,
      totalPages - 3,
      totalPages - 2,
      totalPages - 1,
      totalPages,
    ];
  }

  return [1, "ellipsis", page - 1, page, page + 1, "ellipsis", totalPages];
}

function groupLabel(key: GroupByKey, item: ArticleListItem): string {
  switch (key) {
    case "source":
      return item.source_name ?? "Unknown Source";
    case "status":
      return item.status || "unknown";
    case "severity":
      return item.severity_label ?? "unscored";
    case "source_type":
      return item.source_type ?? "unknown";
    default:
      return "All Threats";
  }
}

function formatDateSafe(
  value: string | null | undefined,
  pattern: string,
): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return format(date, pattern);
}

// ── ThreatsPage ──────────────────────────────────────────────

export function ThreatsPage() {
  const [filters, setFilters] = React.useState<ArticleFilters>({
    page: 1,
    page_size: 5,
  });
  const [searchInput, setSearchInput] = React.useState("");
  const [categoryInput, setCategoryInput] = React.useState("");
  const [dateFromInput, setDateFromInput] = React.useState("");
  const [dateToInput, setDateToInput] = React.useState("");
  const [groupBy, setGroupBy] = React.useState<GroupByKey>("none");

  const { data, isLoading, isError } = useArticles(filters);
  const { data: sources } = useSources();

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    setFilters((prev) => ({
      ...prev,
      search: searchInput || undefined,
      category: categoryInput || undefined,
      date_from: dateFromInput || undefined,
      date_to: dateToInput || undefined,
      page: 1,
    }));
  };

  const handleStatusFilter = (value: string) => {
    setFilters((prev) => ({
      ...prev,
      status: value === "all" ? undefined : value,
      page: 1,
    }));
  };

  const handleSourceFilter = (value: string) => {
    setFilters((prev) => ({
      ...prev,
      source_id: value === "all" ? undefined : value,
      page: 1,
    }));
  };

  const handlePageChange = (page: number) => {
    setFilters((prev) => ({ ...prev, page }));
  };

  const resetFilters = React.useCallback(() => {
    setSearchInput("");
    setCategoryInput("");
    setDateFromInput("");
    setDateToInput("");
    setGroupBy("none");
    setFilters({ page: 1, page_size: 5 });
  }, []);

  const visibleItems = React.useMemo(() => data?.items ?? [], [data?.items]);

  const groupedItems = React.useMemo(() => {
    if (groupBy === "none") {
      return [{ key: "all", title: "All Threats", items: visibleItems }];
    }

    const map = new Map<string, ArticleListItem[]>();
    for (const item of visibleItems) {
      const label = groupLabel(groupBy, item);
      const list = map.get(label);
      if (list) {
        list.push(item);
      } else {
        map.set(label, [item]);
      }
    }

    return [...map.entries()]
      .map(([title, items]) => ({
        key: `${groupBy}:${title}`,
        title,
        items,
      }))
      .sort((a, b) => b.items.length - a.items.length);
  }, [groupBy, visibleItems]);
  const paginationTokens = React.useMemo(() => {
    const currentPage = data?.page ?? 1;
    const totalPages = Math.max(data?.pages ?? 1, 1);
    return buildPaginationTokens(currentPage, totalPages);
  }, [data?.page, data?.pages]);

  const overviewStats = React.useMemo(() => {
    const totals = {
      words: 0,
      iocs: 0,
      cves: 0,
      entities: 0,
      tags: 0,
      techniques: 0,
    };

    for (const item of visibleItems) {
      totals.words += item.word_count ?? 0;
      totals.iocs += item.ioc_count ?? 0;
      totals.cves += item.cve_count ?? 0;
      totals.entities += item.threat_entity_count ?? 0;
      totals.tags += item.tag_count ?? 0;
      totals.techniques += item.technique_count ?? 0;
    }

    return totals;
  }, [visibleItems]);

  return (
    <motion.div
      variants={pageVariants}
      initial="initial"
      animate="animate"
      exit="exit"
      transition={{
        ...pageTransition,
        ease: [0.22, 1, 0.36, 1] as [number, number, number, number],
      }}
      className="mx-auto flex w-full max-w-420 flex-col gap-6"
    >
      {/* Header */}
      <motion.div
        variants={slideInDown}
        initial="initial"
        animate="animate"
        transition={easeSlow}
      >
        <div className="rounded-2xl border border-border bg-linear-to-r from-card via-card to-muted/40 p-5 shadow-sm">
          <h1 className="text-2xl font-bold tracking-tight">Threat Radar</h1>
          <p className="text-sm text-muted-foreground">
            Admin overview of ingested CTI intelligence, enrichment signals,
            source quality, and operational status.
          </p>
          <div className="mt-3 flex flex-wrap items-center gap-2">
            <Badge variant="outline" className="gap-1">
              <Database className="size-3" />
              Cross-table intelligence view
            </Badge>
            <Badge variant="outline" className="gap-1">
              <Layers className="size-3" />
              Group by source, status, severity
            </Badge>
          </div>
        </div>
      </motion.div>

      {/* Severity distribution */}
      <DistributionCards />

      {/* Overview mini-stats */}
      <motion.div
        variants={staggerContainerFast}
        initial="initial"
        animate="animate"
        className="grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-6"
      >
        {[
          { label: "Visible Articles", value: visibleItems.length },
          { label: "Total IOCs", value: overviewStats.iocs },
          { label: "Total CVEs", value: overviewStats.cves },
          { label: "Threat Entities", value: overviewStats.entities },
          { label: "Classification Tags", value: overviewStats.tags },
          { label: "Words Indexed", value: overviewStats.words },
        ].map(({ label, value }, i) => (
          <motion.div
            key={label}
            variants={cardVariants}
            whileHover="hover"
            transition={{ ...ease, delay: i * 0.04 }}
          >
            <Card className="border border-border shadow-sm">
              <CardContent className="p-4">
                <p className="text-xs text-muted-foreground">{label}</p>
                <motion.p
                  className="text-2xl font-semibold tabular-nums"
                  initial={{ opacity: 0, y: 6 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.15 + i * 0.04 }}
                >
                  {value.toLocaleString()}
                </motion.p>
              </CardContent>
            </Card>
          </motion.div>
        ))}
      </motion.div>

      {/* Filters */}
      <motion.div
        variants={slideInLeft}
        initial="initial"
        animate="animate"
        transition={{ ...ease, delay: 0.1 }}
      >
        <Card className="border border-border shadow-sm">
          <CardHeader className="border-b border-border/70 pb-3">
            <CardTitle className="flex items-center gap-2 text-sm">
              <Filter className="size-4" />
              Filters & Grouping
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 px-4 pt-4 sm:px-5">
            <form
              onSubmit={handleSearch}
              className="flex flex-wrap items-end gap-3"
            >
              <div className="relative min-w-80 flex-1">
                <Search className="absolute left-2.5 top-2.5 size-4 text-muted-foreground" />
                <Input
                  placeholder="Search articles..."
                  value={searchInput}
                  onChange={(e) => setSearchInput(e.target.value)}
                  className="w-full pl-8"
                />
              </div>
              <Input
                placeholder="Category / tag (e.g. ransomware)"
                value={categoryInput}
                onChange={(e) => setCategoryInput(e.target.value)}
                className="w-64"
              />
              <div className="flex items-center gap-2">
                <CalendarDays className="size-4 text-muted-foreground" />
                <Input
                  type="date"
                  value={dateFromInput}
                  onChange={(e) => setDateFromInput(e.target.value)}
                  className="w-40"
                />
                <span className="text-xs text-muted-foreground">to</span>
                <Input
                  type="date"
                  value={dateToInput}
                  onChange={(e) => setDateToInput(e.target.value)}
                  className="w-40"
                />
              </div>
              <Button
                type="submit"
                size="sm"
                variant="secondary"
                className="gap-1"
              >
                <Search className="size-3.5" />
                Search
              </Button>
              <Button
                type="button"
                size="sm"
                variant="ghost"
                onClick={resetFilters}
              >
                Reset
              </Button>
            </form>

            <Separator />

            <div className="flex flex-wrap items-center gap-3">
              <Select
                value={filters.source_id ?? "all"}
                onValueChange={handleSourceFilter}
              >
                <SelectTrigger className="w-56">
                  <SelectValue placeholder="Source" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All sources</SelectItem>
                  {(sources ?? []).map((source) => (
                    <SelectItem key={source.id} value={source.id}>
                      {source.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>

              <Select
                value={filters.status ?? "all"}
                onValueChange={handleStatusFilter}
              >
                <SelectTrigger className="w-40">
                  <SelectValue placeholder="Status" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All statuses</SelectItem>
                  <SelectItem value="raw">Raw</SelectItem>
                  <SelectItem value="cleaned">Cleaned</SelectItem>
                  <SelectItem value="enriched">Enriched</SelectItem>
                  <SelectItem value="cve_enriched">CVE Enriched</SelectItem>
                  <SelectItem value="embedded">Embedded</SelectItem>
                  <SelectItem value="failed">Failed</SelectItem>
                </SelectContent>
              </Select>

              <Select
                value={filters.trust_level ?? "all"}
                onValueChange={(v) =>
                  setFilters((prev) => ({
                    ...prev,
                    trust_level:
                      v === "all"
                        ? undefined
                        : (v as "high" | "medium" | "low"),
                    page: 1,
                  }))
                }
              >
                <SelectTrigger className="w-40">
                  <SelectValue placeholder="Source trust" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All trust levels</SelectItem>
                  <SelectItem value="high">High trust</SelectItem>
                  <SelectItem value="medium">Medium trust</SelectItem>
                  <SelectItem value="low">Low trust</SelectItem>
                </SelectContent>
              </Select>

              <Select
                value={groupBy}
                onValueChange={(v) => setGroupBy(v as GroupByKey)}
              >
                <SelectTrigger className="w-44">
                  <SelectValue placeholder="Grouping" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="none">No grouping</SelectItem>
                  <SelectItem value="source">Group by source</SelectItem>
                  <SelectItem value="status">Group by status</SelectItem>
                  <SelectItem value="severity">Group by severity</SelectItem>
                  <SelectItem value="source_type">
                    Group by source type
                  </SelectItem>
                </SelectContent>
              </Select>

              <Badge variant="secondary" className="text-xs">
                {groupedItems.length} group
                {groupedItems.length !== 1 ? "s" : ""}
              </Badge>
            </div>
          </CardContent>
        </Card>
      </motion.div>

      {/* Articles Table */}
      <motion.div
        variants={fadeIn}
        initial="initial"
        animate="animate"
        transition={{ ...ease, delay: 0.18 }}
      >
        <Card className="border border-border shadow-sm">
          <CardHeader className="border-b border-border/70">
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="text-sm">CTI Articles</CardTitle>
                <CardDescription>
                  {data?.total ?? 0} article(s) found • showing{" "}
                  {visibleItems.length} on this page
                </CardDescription>
                <div className="mt-3 flex items-center gap-2">
                  <span className="text-xs font-medium text-muted-foreground">
                    Rows per page
                  </span>
                  <Select
                    value={String(filters.page_size ?? 5)}
                    onValueChange={(value) =>
                      setFilters((prev) => ({
                        ...prev,
                        page: 1,
                        page_size: Number(value),
                      }))
                    }
                  >
                    <SelectTrigger className="h-8 w-20 text-xs">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {[5, 10, 25, 50, 100].map((size) => (
                        <SelectItem key={size} value={String(size)}>
                          {size}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              </div>
            </div>
          </CardHeader>
          <CardContent className="p-0">
            {isLoading ? (
              <div className="flex items-center justify-center p-12">
                <Loader2 className="size-6 animate-spin text-muted-foreground" />
              </div>
            ) : isError ? (
              <div className="flex flex-col items-center gap-2 p-12 text-center text-muted-foreground">
                <AlertTriangle className="size-8 text-destructive" />
                <p className="text-sm">Failed to load articles.</p>
                <p className="text-xs">
                  Check that backend services are running.
                </p>
              </div>
            ) : !visibleItems.length ? (
              <DataTableEmptyState
                badgeLabel="CTI Articles"
                title="No articles found"
                description="Trigger a CTI ingestion cycle or reset the current filters to expand your result set."
                actionLabel="Reset Filters"
                onAction={resetFilters}
                actionIcon={Filter}
                className="p-5 md:p-6"
              />
            ) : (
              <div className="space-y-5 p-2 sm:p-3 lg:p-4">
                {groupedItems.map((group) => (
                  <div
                    key={group.key}
                    className="overflow-hidden rounded-xl border border-border bg-card/80 shadow-sm"
                  >
                    <motion.div
                      initial={{ opacity: 0, x: -8 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ duration: 0.25 }}
                      className="flex items-center justify-between border-b border-border bg-muted/30 px-4 py-2"
                    >
                      <div className="flex items-center gap-2">
                        <Network className="size-4 text-muted-foreground" />
                        <p className="text-sm font-semibold">{group.title}</p>
                      </div>
                      <Badge variant="outline" className="text-xs">
                        {group.items.length} item
                        {group.items.length !== 1 ? "s" : ""}
                      </Badge>
                    </motion.div>
                    <div className="overflow-x-auto">
                      <Table className="min-w-340 table-fixed">
                        <TableHeader className="bg-muted/35">
                          <TableRow>
                            <TableHead className="w-[38%] px-3 text-[11px] uppercase tracking-wide">
                              Threat
                            </TableHead>
                            <TableHead className="w-[16%] px-3 text-[11px] uppercase tracking-wide">
                              Source
                            </TableHead>
                            <TableHead className="w-[14%] px-3 text-[11px] uppercase tracking-wide">
                              Pipeline
                            </TableHead>
                            <TableHead className="w-[24%] px-3 text-[11px] uppercase tracking-wide">
                              Dates
                            </TableHead>
                            <TableHead className="w-[8%] px-3 text-[11px] uppercase tracking-wide" />
                          </TableRow>
                        </TableHeader>
                        <TableBody>
                          {group.items.map((article, rowIdx) => (
                            <motion.tr
                              key={article.id}
                              variants={tableRowVariants}
                              initial="initial"
                              animate="animate"
                              transition={{ ...ease, delay: rowIdx * 0.03 }}
                              className="group align-top border-border/70 transition-colors hover:bg-accent/35 border-b"
                            >
                              <TableCell className="space-y-2 px-3 py-3">
                                <Link
                                  href={`/dashboard/threats/${article.id}`}
                                  className="line-clamp-2 text-sm font-semibold leading-snug text-foreground/95 hover:underline"
                                >
                                  {article.title}
                                </Link>
                                <div className="flex flex-wrap items-center gap-1.5 text-[11px] text-muted-foreground">
                                  <Badge
                                    variant="outline"
                                    className="text-[10px]"
                                  >
                                    {article.language ?? "n/a"}
                                  </Badge>
                                  <Badge
                                    variant="outline"
                                    className="text-[10px]"
                                  >
                                    {(article.word_count ?? 0).toLocaleString()}{" "}
                                    words
                                  </Badge>
                                  <Badge
                                    variant="secondary"
                                    className="text-[10px]"
                                  >
                                    IOC {article.ioc_count}
                                  </Badge>
                                  <Badge
                                    variant="secondary"
                                    className="text-[10px]"
                                  >
                                    CVE {article.cve_count}
                                  </Badge>
                                  <Badge
                                    variant="secondary"
                                    className="text-[10px]"
                                  >
                                    ENT {article.threat_entity_count}
                                  </Badge>
                                  <Badge
                                    variant="secondary"
                                    className="text-[10px]"
                                  >
                                    TAG {article.tag_count}
                                  </Badge>
                                  <Badge
                                    variant="secondary"
                                    className="text-[10px]"
                                  >
                                    TTP {article.technique_count}
                                  </Badge>
                                </div>
                              </TableCell>

                              <TableCell className="space-y-2 px-3 py-3">
                                <p className="line-clamp-2 text-xs font-semibold text-foreground/90">
                                  {article.source_name ?? "Unknown Source"}
                                </p>
                                <div className="flex flex-wrap items-center gap-1.5">
                                  <Badge
                                    variant="outline"
                                    className="text-[10px] uppercase"
                                  >
                                    {article.source_type ?? "unknown"}
                                  </Badge>
                                  <TrustBadge
                                    trust={article.source_trust_level}
                                  />
                                </div>
                              </TableCell>

                              <TableCell className="space-y-2 px-3 py-3">
                                <StatusBadge status={article.status} />
                                {article.status === "rejected" &&
                                  article.rejection_reason && (
                                    <p className="text-[10px] text-destructive/80 leading-tight">
                                      {article.rejection_reason}
                                    </p>
                                  )}
                                {article.severity_label ? (
                                  <div>
                                    <SeverityBadge
                                      severity={article.severity_label}
                                    />
                                    <p className="mt-1 text-[11px] text-muted-foreground">
                                      Risk{" "}
                                      {article.risk_score != null
                                        ? article.risk_score.toFixed(2)
                                        : "n/a"}
                                    </p>
                                  </div>
                                ) : (
                                  <Badge
                                    variant="outline"
                                    className="text-[10px] text-muted-foreground"
                                  >
                                    Unscored
                                  </Badge>
                                )}
                              </TableCell>

                              <TableCell className="space-y-1.5 px-3 py-3 text-[11px] text-muted-foreground">
                                <p>
                                  Created:{" "}
                                  {formatDateSafe(
                                    article.created_at,
                                    "MMM d, yyyy HH:mm",
                                  )}
                                </p>
                                <p>
                                  Published:{" "}
                                  {formatDateSafe(
                                    article.published_at,
                                    "MMM d, yyyy HH:mm",
                                  )}
                                </p>
                                <p>
                                  Updated:{" "}
                                  {formatDateSafe(
                                    article.updated_at,
                                    "MMM d, yyyy HH:mm",
                                  )}
                                </p>
                              </TableCell>

                              <TableCell className="px-3 py-3">
                                <div className="flex items-center gap-1.5">
                                  {article.url && (
                                    <Button
                                      variant="ghost"
                                      size="icon"
                                      className="size-7"
                                      asChild
                                    >
                                      <a
                                        href={article.url}
                                        target="_blank"
                                        rel="noopener noreferrer"
                                        aria-label="Open source article"
                                      >
                                        <ExternalLink className="size-3.5" />
                                      </a>
                                    </Button>
                                  )}
                                  <Button
                                    variant="ghost"
                                    size="icon"
                                    className="size-7"
                                    asChild
                                  >
                                    <Link
                                      href={`/dashboard/threats/${article.id}`}
                                      aria-label="Open threat detail"
                                    >
                                      <ChevronRight className="size-4" />
                                    </Link>
                                  </Button>
                                </div>
                              </TableCell>
                            </motion.tr>
                          ))}
                        </TableBody>
                      </Table>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
          {data && data.pages > 1 && (
            <div className="border-t border-border/80 px-4 py-3">
              <Pagination className="mx-0 w-auto justify-start">
                <PaginationContent>
                  <PaginationItem>
                    <PaginationPrevious
                      href="#"
                      onClick={(event) => {
                        event.preventDefault();
                        if (data.page > 1) handlePageChange(data.page - 1);
                      }}
                      className={
                        data.page <= 1 ? "pointer-events-none opacity-50" : ""
                      }
                    />
                  </PaginationItem>

                  {paginationTokens.map((token, index) => {
                    if (token === "ellipsis") {
                      return (
                        <PaginationItem key={`ellipsis-${index}`}>
                          <PaginationEllipsis />
                        </PaginationItem>
                      );
                    }

                    return (
                      <PaginationItem key={token}>
                        <PaginationLink
                          href="#"
                          isActive={data.page === token}
                          onClick={(event) => {
                            event.preventDefault();
                            handlePageChange(token);
                          }}
                        >
                          {token}
                        </PaginationLink>
                      </PaginationItem>
                    );
                  })}

                  <PaginationItem>
                    <PaginationNext
                      href="#"
                      onClick={(event) => {
                        event.preventDefault();
                        if (data.page < data.pages)
                          handlePageChange(data.page + 1);
                      }}
                      className={
                        data.page >= data.pages
                          ? "pointer-events-none opacity-50"
                          : ""
                      }
                    />
                  </PaginationItem>
                </PaginationContent>
              </Pagination>
            </div>
          )}
        </Card>
      </motion.div>
    </motion.div>
  );
}
