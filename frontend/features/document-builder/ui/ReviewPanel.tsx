"use client";

import * as React from "react";
import { motion } from "motion/react";
import {
  CheckCircle2,
  XCircle,
  Loader2,
  FileText,
  Layers,
  Server,
  ArrowRightLeft,
} from "lucide-react";
import {
  staggerContainer,
  cardVariants,
  easeSlow,
} from "@/lib/motion";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import type { PreviewSection } from "../types";

interface ReviewPanelProps {
  previewSections: PreviewSection[];
  onFinalize: () => void;
  isFinalizing: boolean;
  canFinalize: boolean;
}

export function ReviewPanel({
  previewSections,
  onFinalize,
  isFinalizing,
  canFinalize,
}: ReviewPanelProps) {
  const zoneSections = previewSections.filter(
    (s) => s.title.toLowerCase().includes("zone"),
  );
  const assetSections = previewSections.filter(
    (s) => s.title.toLowerCase().includes("asset"),
  );
  const flowSections = previewSections.filter(
    (s) => s.title.toLowerCase().includes("flow"),
  );

  const zoneCount = zoneSections.reduce((acc, s) => acc + s.items.length, 0);
  const assetCount = assetSections.reduce((acc, s) => acc + s.items.length, 0);
  const flowCount = flowSections.reduce((acc, s) => acc + s.items.length, 0);

  const completeSections = previewSections.filter((s) => s.complete).length;
  const totalSections = previewSections.length;

  return (
    <div className="space-y-6">
      {/* Summary Stats */}
      <motion.div
        variants={staggerContainer}
        initial="initial"
        animate="animate"
        className="grid grid-cols-2 gap-3 sm:grid-cols-4"
      >
        <motion.div variants={cardVariants} transition={easeSlow}>
          <Card className="shadow-sm">
            <CardContent className="flex items-center gap-2 pt-0">
              <Layers className="size-4 text-emerald-500" />
              <div>
                <p className="text-lg font-semibold tabular-nums">{zoneCount}</p>
                <p className="text-xs text-muted-foreground">Zones</p>
              </div>
            </CardContent>
          </Card>
        </motion.div>
        <motion.div variants={cardVariants} transition={easeSlow}>
          <Card className="shadow-sm">
            <CardContent className="flex items-center gap-2 pt-0">
              <Server className="size-4 text-amber-500" />
              <div>
                <p className="text-lg font-semibold tabular-nums">{assetCount}</p>
                <p className="text-xs text-muted-foreground">Assets</p>
              </div>
            </CardContent>
          </Card>
        </motion.div>
        <motion.div variants={cardVariants} transition={easeSlow}>
          <Card className="shadow-sm">
            <CardContent className="flex items-center gap-2 pt-0">
              <ArrowRightLeft className="size-4 text-purple-500" />
              <div>
                <p className="text-lg font-semibold tabular-nums">{flowCount}</p>
                <p className="text-xs text-muted-foreground">Flows</p>
              </div>
            </CardContent>
          </Card>
        </motion.div>
        <motion.div variants={cardVariants} transition={easeSlow}>
          <Card className="shadow-sm">
            <CardContent className="flex items-center gap-2 pt-0">
              <FileText className="size-4 text-blue-500" />
              <div>
                <p className="text-lg font-semibold tabular-nums">
                  {completeSections}/{totalSections}
                </p>
                <p className="text-xs text-muted-foreground">Sections</p>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      </motion.div>

      {/* Validation Status */}
      <Card className="shadow-sm">
        <CardHeader>
          <CardTitle>Validation Status</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-2">
            {previewSections.map((section) => (
              <div
                key={section.title}
                className="flex items-center justify-between rounded-md border border-border px-3 py-2"
              >
                <span className="text-xs font-medium">{section.title}</span>
                {section.complete ? (
                  <div className="flex items-center gap-1.5">
                    <CheckCircle2 className="size-3.5 text-emerald-500" />
                    <Badge variant="secondary" className="text-emerald-600 dark:text-emerald-400">
                      Complete
                    </Badge>
                  </div>
                ) : (
                  <div className="flex items-center gap-1.5">
                    <XCircle className="size-3.5 text-destructive" />
                    <Badge variant="destructive">Incomplete</Badge>
                  </div>
                )}
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Finalize */}
      <Button
        size="lg"
        className="w-full"
        disabled={!canFinalize || isFinalizing}
        onClick={onFinalize}
      >
        {isFinalizing ? (
          <>
            <Loader2 className="size-4 animate-spin" />
            Generating Document...
          </>
        ) : (
          <>
            <FileText className="size-4" />
            Generate Architecture Document
          </>
        )}
      </Button>

      {!canFinalize && !isFinalizing && (
        <p className="text-center text-xs text-muted-foreground">
          All sections must be complete before generating the document.
        </p>
      )}
    </div>
  );
}
