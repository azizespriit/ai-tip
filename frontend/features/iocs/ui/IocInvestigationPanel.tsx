"use client";

import * as React from "react";
import { format } from "date-fns";
import {
  AlertTriangle,
  Clock,
  Copy,
  ExternalLink,
  Eye,
  FileCode,
  GitBranch,
  History,
  Loader2,
  Network,
  ShieldCheck,
  ShieldOff,
  Shield,
  X,
} from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Kbd } from "@/components/ui/kbd";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";

import {
  type IOCItem,
  type IOCType,
  IOC_TYPE_CONFIG,
  getConfidenceLevel,
  CONFIDENCE_CONFIG,
} from "../types";
import { useArticleDetail } from "@/features/threats/hooks";

// ── Overview Tab ────────────────────────────────────────────

function OverviewTab({ ioc }: { ioc: IOCItem }) {
  const level = getConfidenceLevel(ioc.confidence);
  const confidenceCfg = CONFIDENCE_CONFIG[level];
  const typeCfg =
    IOC_TYPE_CONFIG[ioc.ioc_type as IOCType] ?? IOC_TYPE_CONFIG.filename;
  const article = useArticleDetail(ioc.article_id);

  return (
    <div className="flex flex-col gap-4">
      {/* Threat Level Banner */}
      <div
        className={`flex items-center gap-3 rounded-lg border p-3 ${confidenceCfg.bgColor} ${confidenceCfg.borderColor}`}
      >
        <div
          className={`grid size-10 place-items-center rounded-lg ${confidenceCfg.bgColor}`}
        >
          <Shield className={`size-5 ${confidenceCfg.color}`} />
        </div>
        <div>
          <p className={`text-sm font-bold ${confidenceCfg.color}`}>
            {confidenceCfg.label} Confidence
          </p>
          <p className="text-xs text-muted-foreground">
            {ioc.confidence != null
              ? `${(ioc.confidence * 100).toFixed(1)}% confidence score`
              : "Confidence not assessed"}
          </p>
        </div>
      </div>

      {/* Details Grid */}
      <div className="grid grid-cols-2 gap-3">
        <DetailCard
          label="IOC Type"
          value={
            <Badge
              variant="outline"
              className={`${typeCfg.bgColor} ${typeCfg.borderColor} ${typeCfg.color} text-[10px]`}
            >
              {typeCfg.label}
            </Badge>
          }
        />
        <DetailCard
          label="Extraction"
          value={
            <span className="text-xs font-medium capitalize">
              {ioc.extraction_method}
            </span>
          }
        />
        <DetailCard
          label="First Seen"
          value={
            <span className="flex items-center gap-1 text-xs">
              <Clock className="size-3 text-muted-foreground" />
              {format(new Date(ioc.first_seen_at), "MMM d, yyyy HH:mm")}
            </span>
          }
        />
        <DetailCard
          label="Last Seen"
          value={
            <span className="flex items-center gap-1 text-xs">
              <Clock className="size-3 text-muted-foreground" />
              {format(new Date(ioc.last_seen_at), "MMM d, yyyy HH:mm")}
            </span>
          }
        />
      </div>

      {/* Context */}
      {ioc.context && (
        <div className="rounded-lg border border-border bg-muted/30 p-3">
          <p className="mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
            Context
          </p>
          <p className="text-xs leading-relaxed text-foreground/80">
            {ioc.context}
          </p>
        </div>
      )}

      {/* Source Article */}
      <div className="rounded-lg border border-border bg-muted/30 p-3">
        <p className="mb-2 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
          Source Article
        </p>
        {article.isLoading ? (
          <div className="flex flex-col gap-2">
            <Skeleton className="h-4 w-3/4" />
            <Skeleton className="h-3 w-1/2" />
          </div>
        ) : article.data ? (
          <div className="flex flex-col gap-1.5">
            <p className="line-clamp-2 text-xs font-medium leading-snug">
              {article.data.title}
            </p>
            <div className="flex items-center gap-2 text-[11px] text-muted-foreground">
              <Badge variant="secondary" className="text-[10px]">
                {article.data.status}
              </Badge>
              {article.data.published_at && (
                <span>
                  {format(new Date(article.data.published_at), "MMM d, yyyy")}
                </span>
              )}
            </div>
            {article.data.url && (
              <a
                href={article.data.url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-xs text-primary hover:underline"
              >
                View source <ExternalLink className="size-3" />
              </a>
            )}
          </div>
        ) : (
          <p className="text-xs text-muted-foreground">
            Article not found or not accessible.
          </p>
        )}
      </div>

      {/* Related IOCs from same article */}
      {article.data && article.data.iocs.length > 1 && (
        <div className="rounded-lg border border-border bg-muted/30 p-3">
          <p className="mb-2 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
            Co-occurring IOCs ({article.data.iocs.length - 1})
          </p>
          <div className="flex flex-wrap gap-1.5">
            {article.data.iocs
              .filter((related) => related.id !== ioc.id)
              .slice(0, 10)
              .map((related) => {
                const rCfg =
                  IOC_TYPE_CONFIG[related.ioc_type as IOCType] ??
                  IOC_TYPE_CONFIG.filename;
                return (
                  <Badge
                    key={related.id}
                    variant="outline"
                    className={`${rCfg.bgColor} ${rCfg.borderColor} ${rCfg.color} font-mono text-[10px]`}
                  >
                    {related.value.length > 30
                      ? `${related.value.slice(0, 27)}...`
                      : related.value}
                  </Badge>
                );
              })}
            {article.data.iocs.length > 11 && (
              <Badge variant="outline" className="text-[10px]">
                +{article.data.iocs.length - 11} more
              </Badge>
            )}
          </div>
        </div>
      )}

      {/* Related CVEs */}
      {article.data && article.data.cves.length > 0 && (
        <div className="rounded-lg border border-border bg-muted/30 p-3">
          <p className="mb-2 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
            Associated CVEs ({article.data.cves.length})
          </p>
          <div className="flex flex-col gap-2">
            {article.data.cves.slice(0, 5).map((cve) => (
              <div
                key={cve.id}
                className="flex items-center justify-between rounded border border-border/50 bg-background/50 px-2.5 py-1.5"
              >
                <a
                  href={`https://nvd.nist.gov/vuln/detail/${cve.cve_id}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 font-mono text-xs font-medium text-primary hover:underline"
                >
                  {cve.cve_id}
                  <ExternalLink className="size-2.5" />
                </a>
                <div className="flex items-center gap-2">
                  {cve.cvss_base_score != null && (
                    <Badge
                      variant={
                        cve.cvss_base_score >= 9
                          ? "destructive"
                          : cve.cvss_base_score >= 7
                            ? "default"
                            : "secondary"
                      }
                      className="text-[10px]"
                    >
                      CVSS {cve.cvss_base_score.toFixed(1)}
                    </Badge>
                  )}
                  {cve.in_kev && (
                    <Badge variant="destructive" className="text-[10px]">
                      KEV
                    </Badge>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function DetailCard({
  label,
  value,
}: {
  label: string;
  value: React.ReactNode;
}) {
  return (
    <div className="rounded-lg border border-border bg-muted/30 px-3 py-2">
      <p className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
        {label}
      </p>
      {value}
    </div>
  );
}

// ── Relationships Tab (SVG Graph) ───────────────────────────

function RelationshipsTab({ ioc }: { ioc: IOCItem }) {
  const article = useArticleDetail(ioc.article_id);

  if (article.isLoading) {
    return (
      <div className="flex items-center justify-center py-20">
        <Loader2 className="size-6 animate-spin text-muted-foreground" />
      </div>
    );
  }

  if (!article.data) {
    return (
      <div className="flex flex-col items-center gap-2 py-12 text-center">
        <Network className="size-8 text-muted-foreground" />
        <p className="text-xs text-muted-foreground">
          No relationship data available.
        </p>
      </div>
    );
  }

  const a = article.data;
  const relatedIocs = a.iocs.filter((r) => r.id !== ioc.id).slice(0, 6);
  const cves = a.cves.slice(0, 4);
  const entities = a.threat_entities.slice(0, 4);
  const techniques = a.attack_techniques.slice(0, 4);

  // Build nodes for radial layout
  type GraphNode = {
    id: string;
    label: string;
    type: "ioc" | "article" | "cve" | "entity" | "technique";
    color: string;
  };

  const nodes: GraphNode[] = [
    {
      id: "center",
      label: ioc.value.length > 20 ? `${ioc.value.slice(0, 17)}...` : ioc.value,
      type: "ioc",
      color: "#3b82f6",
    },
    {
      id: "article",
      label: a.title.length > 25 ? `${a.title.slice(0, 22)}...` : a.title,
      type: "article",
      color: "#8b5cf6",
    },
    ...relatedIocs.map((r) => ({
      id: r.id,
      label: r.value.length > 18 ? `${r.value.slice(0, 15)}...` : r.value,
      type: "ioc" as const,
      color: "#3b82f6",
    })),
    ...cves.map((c) => ({
      id: c.id,
      label: c.cve_id,
      type: "cve" as const,
      color: "#ef4444",
    })),
    ...entities.map((e) => ({
      id: e.id,
      label: e.value.length > 18 ? `${e.value.slice(0, 15)}...` : e.value,
      type: "entity" as const,
      color: "#f59e0b",
    })),
    ...techniques.map((t) => ({
      id: `tech-${t.technique_id}`,
      label: t.technique_id,
      type: "technique" as const,
      color: "#10b981",
    })),
  ];

  const outerNodes = nodes.slice(1);
  const cx = 200;
  const cy = 180;
  const radius = 130;

  const nodeTypeColors: Record<string, string> = {
    ioc: "#3b82f6",
    article: "#8b5cf6",
    cve: "#ef4444",
    entity: "#f59e0b",
    technique: "#10b981",
  };

  return (
    <div className="flex flex-col gap-3">
      {/* Legend */}
      <div className="flex flex-wrap items-center gap-3 px-1">
        {[
          { type: "ioc", label: "IOC" },
          { type: "article", label: "Article" },
          { type: "cve", label: "CVE" },
          { type: "entity", label: "Entity" },
          { type: "technique", label: "ATT&CK" },
        ].map((item) => (
          <div key={item.type} className="flex items-center gap-1.5">
            <div
              className="size-2.5 rounded-full"
              style={{ backgroundColor: nodeTypeColors[item.type] }}
            />
            <span className="text-[10px] text-muted-foreground">
              {item.label}
            </span>
          </div>
        ))}
      </div>

      {/* SVG Graph */}
      <div className="overflow-hidden rounded-lg border border-border bg-background/50">
        <svg viewBox="0 0 400 360" className="h-auto w-full">
          {/* Edges */}
          {outerNodes.map((node, i) => {
            const angle = (2 * Math.PI * i) / outerNodes.length - Math.PI / 2;
            const nx = cx + radius * Math.cos(angle);
            const ny = cy + radius * Math.sin(angle);
            return (
              <line
                key={`edge-${node.id}`}
                x1={cx}
                y1={cy}
                x2={nx}
                y2={ny}
                stroke={node.color}
                strokeWidth="1.5"
                strokeOpacity="0.3"
                strokeDasharray={node.type === "article" ? "none" : "4 2"}
              />
            );
          })}

          {/* Outer nodes */}
          {outerNodes.map((node, i) => {
            const angle = (2 * Math.PI * i) / outerNodes.length - Math.PI / 2;
            const nx = cx + radius * Math.cos(angle);
            const ny = cy + radius * Math.sin(angle);
            return (
              <g key={`node-${node.id}`}>
                <circle
                  cx={nx}
                  cy={ny}
                  r="22"
                  fill={node.color}
                  fillOpacity="0.15"
                  stroke={node.color}
                  strokeWidth="1.5"
                  className="transition-all duration-200 hover:fill-opacity-30"
                />
                <text
                  x={nx}
                  y={ny}
                  textAnchor="middle"
                  dominantBaseline="middle"
                  fill="currentColor"
                  fontSize="8"
                  className="pointer-events-none fill-foreground"
                >
                  {node.label.length > 14
                    ? `${node.label.slice(0, 12)}..`
                    : node.label}
                </text>
              </g>
            );
          })}

          {/* Center node */}
          <circle
            cx={cx}
            cy={cy}
            r="30"
            fill="#3b82f6"
            fillOpacity="0.2"
            stroke="#3b82f6"
            strokeWidth="2"
          />
          <circle cx={cx} cy={cy} r="5" fill="#3b82f6" />
          <text
            x={cx}
            y={cy + 18}
            textAnchor="middle"
            fill="currentColor"
            fontSize="9"
            fontWeight="600"
            className="fill-foreground"
          >
            {nodes[0].label}
          </text>
        </svg>
      </div>

      {/* Connection summary */}
      <div className="grid grid-cols-2 gap-2">
        <div className="flex items-center gap-2 rounded border border-border bg-muted/30 px-2.5 py-2">
          <GitBranch className="size-3.5 text-blue-400" />
          <div>
            <p className="text-xs font-medium">{relatedIocs.length}</p>
            <p className="text-[10px] text-muted-foreground">Co-IOCs</p>
          </div>
        </div>
        <div className="flex items-center gap-2 rounded border border-border bg-muted/30 px-2.5 py-2">
          <AlertTriangle className="size-3.5 text-red-400" />
          <div>
            <p className="text-xs font-medium">{cves.length}</p>
            <p className="text-[10px] text-muted-foreground">CVEs</p>
          </div>
        </div>
        <div className="flex items-center gap-2 rounded border border-border bg-muted/30 px-2.5 py-2">
          <Eye className="size-3.5 text-amber-400" />
          <div>
            <p className="text-xs font-medium">{entities.length}</p>
            <p className="text-[10px] text-muted-foreground">Entities</p>
          </div>
        </div>
        <div className="flex items-center gap-2 rounded border border-border bg-muted/30 px-2.5 py-2">
          <Shield className="size-3.5 text-emerald-400" />
          <div>
            <p className="text-xs font-medium">{techniques.length}</p>
            <p className="text-[10px] text-muted-foreground">ATT&CK</p>
          </div>
        </div>
      </div>
    </div>
  );
}

// ── Raw Data Tab ────────────────────────────────────────────

function RawDataTab({ ioc }: { ioc: IOCItem }) {
  const json = JSON.stringify(ioc, null, 2);

  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center justify-between">
        <p className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
          Raw JSON
        </p>
        <Button
          variant="ghost"
          size="sm"
          className="h-6 gap-1 text-[10px]"
          onClick={() => {
            navigator.clipboard.writeText(json);
            toast.success("JSON copied to clipboard");
          }}
        >
          <Copy className="size-3" />
          Copy
        </Button>
      </div>
      <div className="overflow-auto rounded-lg border border-border bg-background/80 p-3">
        <pre className="font-mono text-[11px] leading-relaxed text-foreground/80">
          {json}
        </pre>
      </div>
    </div>
  );
}

// ── History Tab ─────────────────────────────────────────────

function HistoryTab({ ioc }: { ioc: IOCItem }) {
  const events = [
    {
      time: ioc.first_seen_at,
      action: "First observed",
      detail: `Extracted via ${ioc.extraction_method}`,
      icon: Eye,
      color: "text-blue-400",
    },
    {
      time: ioc.last_seen_at,
      action: "Last seen",
      detail: `In article ${ioc.article_id.slice(0, 8)}...`,
      icon: Clock,
      color: "text-emerald-400",
    },
  ];

  // Add confidence assessment if present
  if (ioc.confidence != null) {
    events.splice(1, 0, {
      time: ioc.first_seen_at,
      action: "Confidence assessed",
      detail: `Score: ${(ioc.confidence * 100).toFixed(1)}%`,
      icon: Shield,
      color: "text-amber-400",
    });
  }

  return (
    <div className="flex flex-col">
      <p className="mb-3 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
        Activity Timeline
      </p>
      <div className="relative flex flex-col gap-0">
        {/* Timeline line */}
        <div className="absolute left-3.75 top-0 h-full w-px bg-border" />

        {events.map((event, i) => {
          const Icon = event.icon;
          return (
            <div key={i} className="relative flex gap-3 pb-6 last:pb-0">
              <div
                className={`relative z-10 grid size-8 shrink-0 place-items-center rounded-full border border-border bg-card`}
              >
                <Icon className={`size-3.5 ${event.color}`} />
              </div>
              <div className="flex-1 pt-0.5">
                <p className="text-xs font-medium">{event.action}</p>
                <p className="text-[11px] text-muted-foreground">
                  {event.detail}
                </p>
                <p className="mt-0.5 text-[10px] text-muted-foreground/70">
                  {format(new Date(event.time), "MMM d, yyyy HH:mm:ss")}
                </p>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

// ── Main Investigation Panel ────────────────────────────────

interface IocInvestigationPanelProps {
  ioc: IOCItem | null;
  isLoading: boolean;
  onClose: () => void;
  canManageWhitelist?: boolean;
  onWhitelistToggle?: (ioc: IOCItem) => void;
  whitelistPending?: boolean;
}

export function IocInvestigationPanel({
  ioc,
  isLoading,
  onClose,
  canManageWhitelist = false,
  onWhitelistToggle,
  whitelistPending = false,
}: IocInvestigationPanelProps) {
  if (!ioc && !isLoading) return null;

  return (
    <div className="flex h-full flex-col border-l border-border bg-card">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-border px-4 py-3">
        <div className="flex items-center gap-2 overflow-hidden">
          <div className="grid size-7 shrink-0 place-items-center rounded-md bg-primary/10">
            <Shield className="size-3.5 text-primary" />
          </div>
          <div className="min-w-0">
            <p className="truncate text-sm font-semibold">
              {isLoading ? <Skeleton className="h-4 w-32" /> : "Investigation"}
            </p>
            <p className="truncate font-mono text-[10px] text-muted-foreground">
              {ioc?.value ?? ""}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {ioc && canManageWhitelist && onWhitelistToggle ? (
            <Button
              variant={ioc.is_whitelisted ? "secondary" : "outline"}
              size="sm"
              className="h-7 text-xs"
              onClick={() => onWhitelistToggle(ioc)}
              disabled={whitelistPending}
            >
              {whitelistPending ? (
                <Loader2 className="mr-1 size-3 animate-spin" />
              ) : ioc.is_whitelisted ? (
                <ShieldOff className="mr-1 size-3" />
              ) : (
                <ShieldCheck className="mr-1 size-3" />
              )}
              {ioc.is_whitelisted ? "Remove whitelist" : "Whitelist IOC"}
            </Button>
          ) : null}
          <Tooltip>
            <TooltipTrigger asChild>
              <Button variant="ghost" size="icon-sm" onClick={onClose}>
                <X className="size-4" />
              </Button>
            </TooltipTrigger>
            <TooltipContent>
              Close <Kbd>Esc</Kbd>
            </TooltipContent>
          </Tooltip>
        </div>
      </div>

      {/* Content */}
      {isLoading ? (
        <div className="flex flex-1 items-center justify-center">
          <Loader2 className="size-6 animate-spin text-muted-foreground" />
        </div>
      ) : ioc ? (
        <Tabs
          defaultValue="overview"
          className="flex flex-1 flex-col overflow-hidden"
        >
          <TabsList className="mx-3 mt-3 w-auto justify-start">
            <TabsTrigger value="overview" className="gap-1 text-xs">
              <Eye className="size-3" />
              Overview
            </TabsTrigger>
            <TabsTrigger value="relationships" className="gap-1 text-xs">
              <Network className="size-3" />
              Graph
            </TabsTrigger>
            <TabsTrigger value="raw" className="gap-1 text-xs">
              <FileCode className="size-3" />
              Raw
            </TabsTrigger>
            <TabsTrigger value="history" className="gap-1 text-xs">
              <History className="size-3" />
              History
            </TabsTrigger>
          </TabsList>

          <ScrollArea className="flex-1">
            <div className="p-4">
              <TabsContent value="overview" className="mt-0">
                <OverviewTab ioc={ioc} />
              </TabsContent>
              <TabsContent value="relationships" className="mt-0">
                <RelationshipsTab ioc={ioc} />
              </TabsContent>
              <TabsContent value="raw" className="mt-0">
                <RawDataTab ioc={ioc} />
              </TabsContent>
              <TabsContent value="history" className="mt-0">
                <HistoryTab ioc={ioc} />
              </TabsContent>
            </div>
          </ScrollArea>
        </Tabs>
      ) : null}

      {/* Footer shortcuts */}
      <div className="flex items-center gap-3 border-t border-border px-4 py-2">
        <span className="text-[10px] text-muted-foreground">
          <Kbd className="mr-1">j</Kbd>
          <Kbd>k</Kbd> navigate
        </span>
        <span className="text-[10px] text-muted-foreground">
          <Kbd className="mr-1">Enter</Kbd> open
        </span>
        <span className="text-[10px] text-muted-foreground">
          <Kbd>Esc</Kbd> close
        </span>
      </div>
    </div>
  );
}
