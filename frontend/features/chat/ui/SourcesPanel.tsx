"use client";

import { FileText, Server, Shield, X } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Separator } from "@/components/ui/separator";

import type { ChatSource } from "../types";

/* ── Props ────────────────────────────────────────────────────────── */

interface SourcesPanelProps {
  sources: ChatSource[];
  onClose: () => void;
}

/* ── SourcesPanel ─────────────────────────────────────────────────── */

export function SourcesPanel({ sources, onClose }: SourcesPanelProps) {
  return (
    <div className="flex h-full w-80 flex-col bg-background">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3">
        <div className="flex items-center gap-2">
          <h3 className="text-sm font-semibold">Sources</h3>
          <Badge variant="secondary" className="text-[10px]">
            {sources.length}
          </Badge>
        </div>
        <Button
          variant="ghost"
          size="icon"
          className="h-7 w-7"
          onClick={onClose}
          aria-label="Close sources panel"
        >
          <X className="h-4 w-4" />
        </Button>
      </div>
      <Separator />

      {/* Source cards */}
      <ScrollArea className="flex-1">
        <div className="flex flex-col gap-3 p-4">
          {sources.map((src, i) => (
            <SourceCard key={i} source={src} index={i} />
          ))}
        </div>
      </ScrollArea>
    </div>
  );
}

/* ── SourceCard ───────────────────────────────────────────────────── */

function SourceCard({ source, index }: { source: ChatSource; index: number }) {
  const relevance = Math.round(source.score * 100);

  const icon = source.zone ? (
    <Shield className="h-4 w-4 text-primary" />
  ) : source.asset ? (
    <Server className="h-4 w-4 text-blue-500" />
  ) : (
    <FileText className="h-4 w-4 text-muted-foreground" />
  );

  return (
    <Card className="gap-0 overflow-hidden py-0">
      <CardHeader className="flex flex-row items-center gap-2 px-3 py-2.5">
        {icon}
        <span className="flex-1 truncate text-sm font-medium">
          {source.section ??
            source.zone ??
            source.asset ??
            `Source ${index + 1}`}
        </span>
        <Badge
          variant="outline"
          className="shrink-0 text-[10px] font-normal tabular-nums"
        >
          {relevance}%
        </Badge>
      </CardHeader>
      <CardContent className="space-y-2.5 px-3 pb-3 pt-0">
        {/* Relevance bar */}
        <div className="space-y-1">
          <div className="flex justify-between text-[10px] text-muted-foreground">
            <span>Relevance</span>
            <span className="tabular-nums">{relevance}%</span>
          </div>
          <Progress value={relevance} className="h-1.5" />
        </div>

        {/* Metadata grid */}
        <div className="grid grid-cols-2 gap-x-3 gap-y-1.5 text-xs">
          {source.zone && (
            <>
              <span className="font-medium text-foreground/70">Zone</span>
              <span className="truncate">
                {source.zone}
                {source.zone_type && (
                  <span className="ml-1 opacity-60">({source.zone_type})</span>
                )}
              </span>
            </>
          )}
          {source.asset && (
            <>
              <span className="font-medium text-foreground/70">Asset</span>
              <span className="truncate">
                {source.asset}
                {source.asset_type && (
                  <span className="ml-1 opacity-60">[{source.asset_type}]</span>
                )}
              </span>
            </>
          )}
          {source.criticality && (
            <>
              <span className="font-medium text-foreground/70">
                Criticality
              </span>
              <CriticalityBadge level={source.criticality} />
            </>
          )}
          {source.page != null && (
            <>
              <span className="font-medium text-foreground/70">Page</span>
              <span>{source.page}</span>
            </>
          )}
        </div>

        {source.services_summary && (
          <div className="space-y-1 border-t border-border/50 pt-2">
            <span className="text-[10px] font-medium text-foreground/70">
              Services
            </span>
            <p className="text-xs leading-relaxed text-muted-foreground">
              {source.services_summary}
            </p>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

/* ── CriticalityBadge ─────────────────────────────────────────────── */

function CriticalityBadge({ level }: { level: string }) {
  const colors: Record<string, string> = {
    critical: "text-red-500",
    high: "text-orange-500",
    medium: "text-yellow-600",
    low: "text-green-500",
  };
  const color = colors[level.toLowerCase()] ?? "text-muted-foreground";

  return <span className={`font-medium capitalize ${color}`}>{level}</span>;
}
