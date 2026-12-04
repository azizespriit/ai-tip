"use client";

import * as React from "react";
import { motion } from "motion/react";
import { fadeIn, easeSlow } from "@/lib/motion";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import type { ProgressInfo } from "../types";

interface BuilderProgressHeaderProps {
  progress: ProgressInfo;
}

const STEP_COLORS: Record<string, string> = {
  metadata:
    "bg-blue-500/10 text-blue-600 dark:bg-blue-500/20 dark:text-blue-400",
  zones:
    "bg-emerald-500/10 text-emerald-600 dark:bg-emerald-500/20 dark:text-emerald-400",
  assets:
    "bg-amber-500/10 text-amber-600 dark:bg-amber-500/20 dark:text-amber-400",
  flows:
    "bg-purple-500/10 text-purple-600 dark:bg-purple-500/20 dark:text-purple-400",
  review:
    "bg-rose-500/10 text-rose-600 dark:bg-rose-500/20 dark:text-rose-400",
};

export function BuilderProgressHeader({ progress }: BuilderProgressHeaderProps) {
  const stepKey = progress.label.toLowerCase().split(" ")[0] ?? "metadata";
  const colorClass = STEP_COLORS[stepKey] ?? STEP_COLORS.metadata;

  return (
    <motion.div
      variants={fadeIn}
      initial="initial"
      animate="animate"
      transition={easeSlow}
      className="flex flex-col gap-3 px-1"
    >
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="text-xs font-medium text-muted-foreground">
            Step {progress.current} of {progress.total}
          </span>
          <Badge
            variant="outline"
            className={`border-transparent ${colorClass}`}
          >
            {progress.label}
          </Badge>
        </div>
        <span className="text-xs tabular-nums text-muted-foreground">
          {progress.percent}%
        </span>
      </div>
      <Progress value={progress.percent} className="h-1.5" />
    </motion.div>
  );
}
