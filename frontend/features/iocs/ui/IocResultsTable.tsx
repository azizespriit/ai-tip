"use client";

import * as React from "react";
import { format } from "date-fns";
import {
  AlertTriangle,
  ArrowUpDown,
  Clock,
  Copy,
  FilterX,
  ShieldCheck,
  ShieldOff,
} from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { DataTableEmptyState } from "@/shared/ui/data-table";

import {
  type IOCItem,
  type IOCSortField,
  type SortDirection,
  type IOCType,
  IOC_TYPE_CONFIG,
  getConfidenceLevel,
  CONFIDENCE_CONFIG,
} from "../types";

// ── Confidence bar ──────────────────────────────────────────

function ConfidenceBar({ confidence }: { confidence: number | null }) {
  const level = getConfidenceLevel(confidence);
  const cfg = CONFIDENCE_CONFIG[level];
  const pct = confidence != null ? Math.round(confidence * 100) : 0;

  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <div className="flex items-center gap-2">
          <div className="h-1.5 w-16 overflow-hidden rounded-full bg-muted">
            <div
              className={`h-full rounded-full transition-all duration-300 ${cfg.bgColor.replace("/10", "")}`}
              style={{ width: `${pct}%` }}
            />
          </div>
          <span className={`font-mono text-[11px] ${cfg.color}`}>
            {confidence != null ? `${pct}%` : "—"}
          </span>
        </div>
      </TooltipTrigger>
      <TooltipContent>
        Confidence: {cfg.label}
        {confidence != null ? ` (${(confidence * 100).toFixed(1)}%)` : ""}
      </TooltipContent>
    </Tooltip>
  );
}

// ── Copyable value ──────────────────────────────────────────

function CopyableValue({ value }: { value: string }) {
  return (
    <button
      onClick={(e) => {
        e.stopPropagation();
        navigator.clipboard.writeText(value);
        toast.success("Copied to clipboard");
      }}
      className="group/copy inline-flex max-w-70 items-center gap-1 text-left font-mono text-xs"
    >
      <span className="truncate">{value}</span>
      <Copy className="hidden size-3 shrink-0 text-muted-foreground group-hover/copy:inline" />
    </button>
  );
}

// ── Type badge ──────────────────────────────────────────────

function TypeBadge({ type }: { type: IOCType }) {
  const cfg = IOC_TYPE_CONFIG[type] ?? IOC_TYPE_CONFIG.filename;
  return (
    <Badge
      variant="outline"
      className={`${cfg.bgColor} ${cfg.borderColor} ${cfg.color} gap-0.5 text-[10px] font-semibold uppercase`}
    >
      {cfg.label}
    </Badge>
  );
}

// ── Table component ─────────────────────────────────────────

interface IocResultsTableProps {
  items: IOCItem[];
  isLoading: boolean;
  isError: boolean;
  selectedIndex: number;
  onRowClick: (index: number) => void;
  activeId: string | null;
  sortBy?: IOCSortField;
  sortOrder?: SortDirection;
  onSortChange?: (field: IOCSortField) => void;
  canManageWhitelist?: boolean;
  onWhitelistToggle?: (ioc: IOCItem) => void;
  whitelistPendingId?: string | null;
  onResetFilters?: () => void;
}

export function IocResultsTable({
  items,
  isLoading,
  isError,
  selectedIndex,
  onRowClick,
  activeId,
  sortBy,
  sortOrder,
  onSortChange,
  canManageWhitelist = false,
  onWhitelistToggle,
  whitelistPendingId = null,
  onResetFilters,
}: IocResultsTableProps) {
  const tableRef = React.useRef<HTMLDivElement>(null);

  // Auto-scroll selected row into view
  React.useEffect(() => {
    if (selectedIndex < 0 || !tableRef.current) return;
    const row = tableRef.current.querySelector(
      `[data-row-index="${selectedIndex}"]`,
    );
    row?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }, [selectedIndex]);

  if (isLoading) {
    return (
      <div className="flex flex-col">
        {/* Skeleton header */}
        <div className="grid grid-cols-[80px_1fr_80px_100px_90px_96px] gap-2 border-b border-border bg-muted/30 px-4 py-2">
          {["Type", "Value", "Method", "Confidence", "Last Seen"].map((h) => (
            <div
              key={h}
              className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground"
            >
              {h}
            </div>
          ))}
          <div className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
            Actions
          </div>
        </div>
        {/* Skeleton rows */}
        {Array.from({ length: 12 }).map((_, i) => (
          <div
            key={i}
            className="grid grid-cols-[80px_1fr_80px_100px_90px_96px] gap-2 border-b border-border/50 px-4 py-2.5"
          >
            <Skeleton className="h-5 w-12" />
            <Skeleton className="h-5 w-full" />
            <Skeleton className="h-5 w-14" />
            <Skeleton className="h-5 w-16" />
            <Skeleton className="h-5 w-16" />
            <Skeleton className="h-5 w-20" />
          </div>
        ))}
      </div>
    );
  }

  if (isError) {
    return (
      <div className="flex flex-col items-center justify-center gap-3 py-20 text-center">
        <div className="grid size-12 place-items-center rounded-xl bg-destructive/10">
          <AlertTriangle className="size-6 text-destructive" />
        </div>
        <div>
          <p className="text-sm font-medium">Failed to load IOCs</p>
          <p className="text-xs text-muted-foreground">
            Check backend connectivity and try again.
          </p>
        </div>
      </div>
    );
  }

  if (items.length === 0) {
    return (
      <DataTableEmptyState
        badgeLabel="IOC Explorer"
        title="No IOCs found"
        description="No indicators match your current query. Ingest CTI articles or reset filters to widen coverage."
        actionLabel={onResetFilters ? "Reset IOC Filters" : undefined}
        onAction={onResetFilters}
        actionIcon={FilterX}
        className="py-8 md:py-10"
      />
    );
  }

  return (
    <div ref={tableRef} className="flex flex-col overflow-auto">
      {/* Header */}
      <div className="sticky top-0 z-10 grid grid-cols-[80px_1fr_80px_100px_90px_96px] gap-2 border-b-2 border-border bg-card px-4 py-2">
        {[
          { key: "ioc_type", label: "Type" },
          { key: "value", label: "Value" },
          { key: "method", label: "Method" },
          { key: "confidence", label: "Confidence" },
          { key: "last_seen_at", label: "Last Seen" },
        ].map((col) => (
          <button
            key={col.key}
            onClick={() => {
              if (!onSortChange) return;
              if (
                col.key === "ioc_type" ||
                col.key === "value" ||
                col.key === "confidence" ||
                col.key === "last_seen_at"
              ) {
                onSortChange(col.key);
              }
            }}
            className="flex items-center gap-1 text-left text-[10px] font-semibold uppercase tracking-wider text-muted-foreground hover:text-foreground"
          >
            {col.label}
            <ArrowUpDown
              className={`size-2.5 ${sortBy === col.key ? "text-primary" : ""}`}
            />
            {sortBy === col.key ? (
              <span className="text-[9px]">
                {sortOrder === "asc" ? "ASC" : "DESC"}
              </span>
            ) : null}
          </button>
        ))}
        <div className="text-left text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
          Actions
        </div>
      </div>

      {/* Rows */}
      {items.map((ioc, index) => {
        const isSelected = index === selectedIndex;
        const isActive = ioc.id === activeId;

        return (
          <div
            key={ioc.id}
            data-row-index={index}
            onClick={() => onRowClick(index)}
            className={`grid cursor-pointer grid-cols-[80px_1fr_80px_100px_90px_96px] gap-2 border-b border-border/50 px-4 py-2 transition-colors duration-100 ${
              isActive
                ? "bg-primary/10 border-l-2 border-l-primary"
                : isSelected
                  ? "bg-accent/50"
                  : "hover:bg-accent/30"
            }`}
          >
            <div className="flex items-center">
              <TypeBadge type={ioc.ioc_type as IOCType} />
            </div>
            <div className="flex items-center overflow-hidden">
              <CopyableValue value={ioc.value} />
              {ioc.is_whitelisted ? (
                <Badge
                  variant="outline"
                  className="ml-2 text-[9px] text-emerald-400"
                >
                  WL
                </Badge>
              ) : null}
            </div>
            <div className="flex items-center">
              <span className="text-[11px] text-muted-foreground">
                {ioc.extraction_method}
              </span>
            </div>
            <div className="flex items-center">
              <ConfidenceBar confidence={ioc.confidence} />
            </div>
            <div className="flex items-center gap-1 text-[11px] text-muted-foreground">
              <Clock className="size-3 shrink-0" />
              {format(new Date(ioc.last_seen_at), "MMM d")}
            </div>
            <div className="flex items-center">
              {canManageWhitelist && onWhitelistToggle ? (
                <Button
                  size="sm"
                  variant={ioc.is_whitelisted ? "secondary" : "outline"}
                  className="h-6 px-2 text-[10px]"
                  disabled={whitelistPendingId === ioc.id}
                  onClick={(e) => {
                    e.stopPropagation();
                    onWhitelistToggle(ioc);
                  }}
                >
                  {ioc.is_whitelisted ? (
                    <ShieldOff className="mr-1 size-3" />
                  ) : (
                    <ShieldCheck className="mr-1 size-3" />
                  )}
                  {ioc.is_whitelisted ? "Unlist" : "Whitelist"}
                </Button>
              ) : null}
            </div>
          </div>
        );
      })}
    </div>
  );
}

// ── Pagination footer ───────────────────────────────────────

interface IocPaginationProps {
  page: number;
  pages: number;
  total: number;
  onPageChange: (page: number) => void;
}

export function IocPagination({
  page,
  pages,
  total,
  onPageChange,
}: IocPaginationProps) {
  if (pages <= 1) return null;

  return (
    <div className="flex items-center justify-between border-t border-border bg-card/50 px-4 py-2">
      <span className="text-[11px] text-muted-foreground">
        Page {page} of {pages} ({total.toLocaleString()} total)
      </span>
      <div className="flex items-center gap-1">
        <Button
          variant="ghost"
          size="sm"
          className="h-7 text-xs"
          disabled={page <= 1}
          onClick={() => onPageChange(page - 1)}
        >
          Prev
        </Button>
        {/* Page numbers */}
        {Array.from({ length: Math.min(5, pages) }).map((_, i) => {
          let pageNum: number;
          if (pages <= 5) {
            pageNum = i + 1;
          } else if (page <= 3) {
            pageNum = i + 1;
          } else if (page >= pages - 2) {
            pageNum = pages - 4 + i;
          } else {
            pageNum = page - 2 + i;
          }
          return (
            <Button
              key={pageNum}
              variant={pageNum === page ? "default" : "ghost"}
              size="sm"
              className="size-7 text-xs"
              onClick={() => onPageChange(pageNum)}
            >
              {pageNum}
            </Button>
          );
        })}
        <Button
          variant="ghost"
          size="sm"
          className="h-7 text-xs"
          disabled={page >= pages}
          onClick={() => onPageChange(page + 1)}
        >
          Next
        </Button>
      </div>
    </div>
  );
}
