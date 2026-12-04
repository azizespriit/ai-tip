"use client";

import * as React from "react";
import {
  Download,
  Filter,
  Globe,
  Hash,
  Link2,
  RefreshCw,
  Search,
  Server,
  ShieldAlert,
  X,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Kbd } from "@/components/ui/kbd";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Slider } from "@/components/ui/slider";
import { Switch } from "@/components/ui/switch";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";

import { IOC_TYPES } from "../types";

const IOC_TYPE_ICONS: Record<string, React.ElementType> = {
  ipv4: Server,
  ipv6: Server,
  domain: Globe,
  url: Link2,
  md5: Hash,
  sha1: Hash,
  sha256: Hash,
  cve: ShieldAlert,
};

interface IocCommandBarProps {
  searchValue: string;
  onSearchChange: (value: string) => void;
  typeFilter: string;
  onTypeFilterChange: (value: string) => void;
  confidenceRange: [number, number];
  onConfidenceChange: (value: [number, number]) => void;
  maliciousOnly: boolean;
  onMaliciousOnlyChange: (value: boolean) => void;
  includeWhitelisted: boolean;
  onIncludeWhitelistedChange: (value: boolean) => void;
  totalCount: number;
  statsByType?: Record<string, number>;
  isLoading: boolean;
  onRefresh: () => void;
  onExport: (format: "csv" | "json") => void;
  exportFormat: "csv" | "json";
  onExportFormatChange: (format: "csv" | "json") => void;
  exportDisabled?: boolean;
}

function detectIOCType(value: string): string | null {
  const trimmed = value.trim();
  if (/^\d{1,3}(\.\d{1,3}){3}$/.test(trimmed)) return "ipv4";
  if (/^[0-9a-f:]{2,39}$/i.test(trimmed) && trimmed.includes(":"))
    return "ipv6";
  if (/^[a-f0-9]{32}$/i.test(trimmed)) return "md5";
  if (/^[a-f0-9]{40}$/i.test(trimmed)) return "sha1";
  if (/^[a-f0-9]{64}$/i.test(trimmed)) return "sha256";
  if (/^CVE-\d{4}-\d+$/i.test(trimmed)) return "cve";
  if (/^https?:\/\//i.test(trimmed)) return "url";
  if (/^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z]{2,})+$/i.test(trimmed))
    return "domain";
  return null;
}

export function IocCommandBar({
  searchValue,
  onSearchChange,
  typeFilter,
  onTypeFilterChange,
  confidenceRange,
  onConfidenceChange,
  maliciousOnly,
  onMaliciousOnlyChange,
  includeWhitelisted,
  onIncludeWhitelistedChange,
  totalCount,
  statsByType,
  isLoading,
  onRefresh,
  onExport,
  exportFormat,
  onExportFormatChange,
  exportDisabled,
}: IocCommandBarProps) {
  const detectedType = searchValue ? detectIOCType(searchValue) : null;
  const topTypes = React.useMemo(
    () =>
      Object.entries(statsByType ?? {})
        .sort((a, b) => b[1] - a[1])
        .slice(0, 3),
    [statsByType],
  );

  return (
    <div className="flex flex-col gap-3 border-b border-border bg-card/50 px-4 py-3">
      {/* Row 1: Search + Actions */}
      <div className="flex items-center gap-3">
        {/* Search */}
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            data-ioc-search
            placeholder="Search IOCs — IP, domain, hash, URL, CVE..."
            value={searchValue}
            onChange={(e) => onSearchChange(e.target.value)}
            className="h-9 bg-background pl-9 pr-20 font-mono text-sm"
          />
          <div className="pointer-events-none absolute right-3 top-1/2 flex -translate-y-1/2 items-center gap-1.5">
            {detectedType && (
              <Badge
                variant="outline"
                className="border-primary/30 bg-primary/10 text-[10px] font-medium uppercase text-primary"
              >
                {detectedType}
              </Badge>
            )}
            <Kbd>/</Kbd>
          </div>
        </div>

        {/* Count */}
        <div className="flex shrink-0 items-center gap-2 text-xs text-muted-foreground">
          <span className="tabular-nums font-medium text-foreground">
            {totalCount.toLocaleString()}
          </span>
          <span>IOC{totalCount !== 1 ? "s" : ""}</span>
        </div>

        {/* Actions */}
        <div className="flex shrink-0 items-center gap-1">
          <Select
            value={exportFormat}
            onValueChange={(value) =>
              onExportFormatChange(value as "csv" | "json")
            }
          >
            <SelectTrigger className="h-8 w-22.5 text-xs">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="csv">CSV</SelectItem>
              <SelectItem value="json">JSON</SelectItem>
            </SelectContent>
          </Select>
          <Tooltip>
            <TooltipTrigger asChild>
              <Button
                variant="ghost"
                size="icon-sm"
                onClick={onRefresh}
                disabled={isLoading}
              >
                <RefreshCw
                  className={`size-3.5 ${isLoading ? "animate-spin" : ""}`}
                />
              </Button>
            </TooltipTrigger>
            <TooltipContent>Refresh</TooltipContent>
          </Tooltip>
          <Tooltip>
            <TooltipTrigger asChild>
              <Button
                variant="ghost"
                size="icon-sm"
                onClick={() => onExport(exportFormat)}
                disabled={exportDisabled}
              >
                <Download className="size-3.5" />
              </Button>
            </TooltipTrigger>
            <TooltipContent>Export {exportFormat.toUpperCase()}</TooltipContent>
          </Tooltip>
        </div>
      </div>

      {topTypes.length > 0 && (
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="text-[10px] uppercase tracking-wider text-muted-foreground">
            Top types
          </span>
          {topTypes.map(([type, count]) => (
            <Badge key={type} variant="outline" className="text-[10px]">
              {type.toUpperCase()} {count}
            </Badge>
          ))}
        </div>
      )}

      {/* Row 2: Filters */}
      <div className="flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
          <Filter className="size-3" />
          <span>Filters</span>
        </div>

        {/* IOC Type */}
        <Select value={typeFilter} onValueChange={onTypeFilterChange}>
          <SelectTrigger className="h-7 w-32.5 text-xs">
            <SelectValue placeholder="IOC Type" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Types</SelectItem>
            {IOC_TYPES.map((t) => {
              const Icon = IOC_TYPE_ICONS[t];
              return (
                <SelectItem key={t} value={t}>
                  <div className="flex items-center gap-1.5">
                    {Icon && <Icon className="size-3" />}
                    {t.toUpperCase()}
                  </div>
                </SelectItem>
              );
            })}
          </SelectContent>
        </Select>

        {/* Confidence slider */}
        <div className="flex items-center gap-2">
          <span className="text-xs text-muted-foreground">Confidence</span>
          <Slider
            value={confidenceRange}
            onValueChange={(v) => onConfidenceChange(v as [number, number])}
            min={0}
            max={100}
            step={5}
            className="w-32"
          />
          <span className="w-16 text-right font-mono text-[10px] text-muted-foreground">
            {confidenceRange[0]}–{confidenceRange[1]}%
          </span>
        </div>

        {/* Malicious Only */}
        <div className="flex items-center gap-1.5">
          <Switch
            checked={maliciousOnly}
            onCheckedChange={onMaliciousOnlyChange}
            className="h-4 w-7 data-[state=checked]:bg-red-500"
          />
          <span className="text-xs text-muted-foreground">Malicious only</span>
        </div>

        <div className="flex items-center gap-1.5">
          <Switch
            checked={includeWhitelisted}
            onCheckedChange={onIncludeWhitelistedChange}
            className="h-4 w-7"
          />
          <span className="text-xs text-muted-foreground">
            Include whitelist
          </span>
        </div>

        {/* Clear filters */}
        {(typeFilter !== "all" ||
          confidenceRange[0] !== 0 ||
          confidenceRange[1] !== 100 ||
          maliciousOnly ||
          includeWhitelisted) && (
          <Button
            variant="ghost"
            size="sm"
            className="h-7 gap-1 text-xs text-muted-foreground"
            onClick={() => {
              onTypeFilterChange("all");
              onConfidenceChange([0, 100]);
              onMaliciousOnlyChange(false);
              onIncludeWhitelistedChange(false);
            }}
          >
            <X className="size-3" />
            Clear
          </Button>
        )}
      </div>
    </div>
  );
}
