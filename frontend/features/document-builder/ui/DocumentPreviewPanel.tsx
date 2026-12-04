"use client";

import * as React from "react";
import { motion } from "motion/react";
import { CheckCircle2, Circle, FileText } from "lucide-react";
import {
  staggerContainer,
  cardVariants,
  easeSlow,
  fadeIn,
} from "@/lib/motion";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import type { PreviewSection, ProgressInfo } from "../types";

interface DocumentPreviewPanelProps {
  previewSections: PreviewSection[];
  progress: ProgressInfo;
}

export function DocumentPreviewPanel({
  previewSections,
  progress,
}: DocumentPreviewPanelProps) {
  const completeSections = previewSections.filter((s) => s.complete).length;
  const totalSections = previewSections.length;
  const completionPercent =
    totalSections > 0
      ? Math.round((completeSections / totalSections) * 100)
      : 0;

  return (
    <div className="flex h-full flex-col">
      {/* Sticky Header */}
      <div className="sticky top-0 z-10 flex items-center justify-between border-b border-border bg-background/95 px-4 py-3 backdrop-blur supports-[backdrop-filter]:bg-background/60">
        <div className="flex items-center gap-2">
          <FileText className="size-4 text-muted-foreground" />
          <h2 className="text-sm font-medium">Document Preview</h2>
        </div>
        <Badge
          variant={completionPercent === 100 ? "default" : "secondary"}
        >
          {completionPercent}% complete
        </Badge>
      </div>

      {/* Content */}
      <ScrollArea className="flex-1">
        <motion.div
          variants={staggerContainer}
          initial="initial"
          animate="animate"
          className="space-y-3 p-4"
        >
          {previewSections.length === 0 ? (
            <motion.div
              variants={fadeIn}
              transition={easeSlow}
              className="flex flex-col items-center justify-center gap-2 py-12 text-center"
            >
              <FileText className="size-8 text-muted-foreground/40" />
              <p className="text-sm text-muted-foreground">
                Start answering questions to see your document take shape.
              </p>
            </motion.div>
          ) : (
            previewSections.map((section) => (
              <motion.div
                key={section.title}
                variants={cardVariants}
                transition={easeSlow}
              >
                <Card className="shadow-sm">
                  <CardHeader className="pb-2">
                    <div className="flex items-center justify-between">
                      <CardTitle className="flex items-center gap-2">
                        {section.complete ? (
                          <CheckCircle2 className="size-3.5 text-emerald-500" />
                        ) : (
                          <Circle className="size-3.5 text-muted-foreground/40" />
                        )}
                        {section.title}
                      </CardTitle>
                      <Badge
                        variant={section.complete ? "default" : "outline"}
                        className={
                          section.complete
                            ? "bg-emerald-500/10 text-emerald-600 dark:bg-emerald-500/20 dark:text-emerald-400"
                            : ""
                        }
                      >
                        {section.complete ? "Complete" : "In progress"}
                      </Badge>
                    </div>
                  </CardHeader>
                  <CardContent>
                    {section.items.length === 0 ? (
                      <p className="text-xs text-muted-foreground italic">
                        Not yet defined
                      </p>
                    ) : (
                      <div className="space-y-2">
                        {section.items.map((item, idx) => (
                          <div
                            key={`${item.label}-${idx}`}
                            className="space-y-1"
                          >
                            <div className="flex items-baseline gap-2">
                              <span className="text-xs font-medium">
                                {item.label}:
                              </span>
                              <span className="text-xs text-muted-foreground">
                                {item.value}
                              </span>
                            </div>
                            {item.sub_items && item.sub_items.length > 0 && (
                              <div className="ml-4 flex flex-wrap gap-1">
                                {item.sub_items.map((sub, sIdx) => (
                                  <Badge
                                    key={`${sub.label}-${sIdx}`}
                                    variant="outline"
                                    className="text-[0.6rem]"
                                  >
                                    {sub.label}: {sub.value}
                                  </Badge>
                                ))}
                              </div>
                            )}
                          </div>
                        ))}
                      </div>
                    )}
                  </CardContent>
                </Card>
              </motion.div>
            ))
          )}
        </motion.div>
      </ScrollArea>
    </div>
  );
}
