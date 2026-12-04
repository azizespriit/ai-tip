"use client";

import {
  FileText,
  Calendar,
  Shield,
  Network,
  Building2,
  MessageSquare,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import type { FullArchitecture } from "../types";

function formatDate(iso: string) {
  return new Date(iso).toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function formatSize(bytes: number) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function confidenceLabel(value: number): {
  label: string;
  variant: "default" | "secondary" | "destructive" | "outline";
} {
  if (value >= 0.8) return { label: "High", variant: "default" };
  if (value >= 0.5) return { label: "Medium", variant: "secondary" };
  return { label: "Low", variant: "destructive" };
}

interface ProfileSummaryCardProps {
  data: FullArchitecture;
}

export function ProfileSummaryCard({ data }: ProfileSummaryCardProps) {
  const { document, profile, zones } = data;
  const profileJson = profile?.profile_json;
  const totalAssets = zones.reduce((sum, z) => sum + z.assets.length, 0);

  const orgName = profileJson?.organization_name;
  const summary = profileJson?.architecture_summary;
  const technologies = profileJson?.technologies;
  const securityControls = profileJson?.security_controls;
  const segmentationNotes = profileJson?.network_segmentation_notes;

  return (
    <Card>
      <CardHeader>
        <div className="flex items-start justify-between gap-4">
          <div className="space-y-1">
            <CardTitle className="flex items-center gap-2 text-lg">
              {orgName ? (
                <>
                  <Building2 className="h-5 w-5 text-primary" />
                  {String(orgName)}
                </>
              ) : (
                <>
                  <FileText className="h-5 w-5 text-primary" />
                  {document.original_filename}
                </>
              )}
            </CardTitle>
            <CardDescription className="flex flex-wrap items-center gap-x-3 gap-y-1">
              <span className="inline-flex items-center gap-1">
                <Network className="h-3.5 w-3.5" />
                {zones.length} zone{zones.length !== 1 && "s"}
              </span>
              <span className="inline-flex items-center gap-1">
                <Shield className="h-3.5 w-3.5" />
                {totalAssets} asset{totalAssets !== 1 && "s"}
              </span>
              <span className="inline-flex items-center gap-1">
                <Calendar className="h-3.5 w-3.5" />
                {formatDate(document.updated_at)}
              </span>
            </CardDescription>
          </div>

          <div className="flex shrink-0 items-center gap-2">
            {/* Confidence badge */}
            {document.profile_confidence != null && (
              <Tooltip>
                <TooltipTrigger asChild>
                  <Badge
                    variant={
                      confidenceLabel(document.profile_confidence).variant
                    }
                  >
                    {(document.profile_confidence * 100).toFixed(0)}% confidence
                  </Badge>
                </TooltipTrigger>
                <TooltipContent>
                  Profile extraction confidence:{" "}
                  {confidenceLabel(document.profile_confidence).label}
                </TooltipContent>
              </Tooltip>
            )}

            {/* Status badge */}
            <Badge
              variant={
                document.status === "completed" ? "default" : "secondary"
              }
            >
              {document.status === "completed"
                ? "Analyzed"
                : document.status === "partial"
                  ? "Partial"
                  : document.status}
            </Badge>

            {/* Chatbot availability */}
            <Tooltip>
              <TooltipTrigger asChild>
                <div className="flex items-center gap-1 rounded-md border px-2 py-1">
                  <MessageSquare className="h-3.5 w-3.5 text-primary" />
                  <span className="text-xs font-medium">RAG ready</span>
                </div>
              </TooltipTrigger>
              <TooltipContent>
                AI chatbot can use this architecture as context
              </TooltipContent>
            </Tooltip>
          </div>
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        {/* Summary */}
        {summary && (
          <p className="text-sm text-muted-foreground">{String(summary)}</p>
        )}

        {/* Metadata grid */}
        <div className="grid grid-cols-2 gap-4 text-sm sm:grid-cols-4">
          <MetaItem label="File" value={document.original_filename} />
          <MetaItem label="Size" value={formatSize(document.file_size_bytes)} />
          <MetaItem
            label="Type"
            value={document.mime_type.split("/").pop() ?? document.mime_type}
          />
          <MetaItem label="Version" value={`v${profile?.version ?? 1}`} />
        </div>

        {/* Technologies */}
        {technologies &&
          Array.isArray(technologies) &&
          technologies.length > 0 && (
            <>
              <Separator />
              <div>
                <p className="mb-2 text-xs font-medium uppercase tracking-wider text-muted-foreground">
                  Technologies
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {technologies.map((tech) => (
                    <Badge
                      key={String(tech)}
                      variant="outline"
                      className="text-xs"
                    >
                      {String(tech)}
                    </Badge>
                  ))}
                </div>
              </div>
            </>
          )}

        {/* Security Controls */}
        {securityControls &&
          Array.isArray(securityControls) &&
          securityControls.length > 0 && (
            <>
              <Separator />
              <div>
                <p className="mb-2 text-xs font-medium uppercase tracking-wider text-muted-foreground">
                  Security Controls
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {securityControls.map((ctrl) => (
                    <Badge
                      key={String(ctrl)}
                      variant="secondary"
                      className="text-xs"
                    >
                      <Shield className="mr-1 h-3 w-3" />
                      {String(ctrl)}
                    </Badge>
                  ))}
                </div>
              </div>
            </>
          )}

        {/* Network segmentation notes */}
        {segmentationNotes && (
          <>
            <Separator />
            <div>
              <p className="mb-1 text-xs font-medium uppercase tracking-wider text-muted-foreground">
                Network Segmentation
              </p>
              <p className="text-sm text-muted-foreground">
                {String(segmentationNotes)}
              </p>
            </div>
          </>
        )}
      </CardContent>
    </Card>
  );
}

function MetaItem({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className="truncate font-medium">{value}</p>
    </div>
  );
}
