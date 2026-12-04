"use client";

import * as React from "react";
import { motion, AnimatePresence } from "motion/react";
import {
  ArrowLeft,
  ArrowRight,
  Loader2,
  SkipForward,
} from "lucide-react";
import {
  fadeIn,
  easeSlow,
} from "@/lib/motion";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { BuilderInputRenderer } from "./BuilderInputRenderer";
import type { QuestionSchema, PreviewSection } from "../types";

interface BuilderQuestionCardProps {
  question: QuestionSchema;
  onAnswer: (answer: any) => void;
  onBack: () => void;
  onSkip: () => void;
  isSubmitting: boolean;
  isFirst: boolean;
  /** Passed through to ReviewPanel when input_type is "review" */
  previewSections?: PreviewSection[];
  onFinalize?: () => void;
  isFinalizing?: boolean;
}

export function BuilderQuestionCard({
  question,
  onAnswer,
  onBack,
  onSkip,
  isSubmitting,
  isFirst,
  previewSections,
  onFinalize,
  isFinalizing,
}: BuilderQuestionCardProps) {
  const [value, setValue] = React.useState<any>(
    question.default_value ?? null,
  );

  // Reset local value when question changes
  React.useEffect(() => {
    setValue(question.default_value ?? null);
  }, [question.question_id, question.default_value]);

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    onAnswer(value);
  }

  const isReview = question.input_type === "review";

  return (
    <AnimatePresence mode="wait">
      <motion.div
        key={question.question_id}
        variants={fadeIn}
        initial="initial"
        animate="animate"
        exit="exit"
        transition={easeSlow}
      >
        <form onSubmit={handleSubmit}>
          <Card className="shadow-sm">
            <CardHeader>
              <div className="flex items-start justify-between gap-2">
                <div className="space-y-1">
                  <CardTitle>{question.title}</CardTitle>
                  {question.description && (
                    <CardDescription>{question.description}</CardDescription>
                  )}
                </div>
                {question.context_label && (
                  <Badge variant="secondary" className="shrink-0">
                    {question.context_label}
                  </Badge>
                )}
              </div>
            </CardHeader>

            <CardContent>
              <BuilderInputRenderer
                question={question}
                value={value}
                onChange={setValue}
                previewSections={previewSections}
                onFinalize={onFinalize}
                isFinalizing={isFinalizing}
              />
            </CardContent>

            {/* Don't show footer nav buttons for review since the ReviewPanel has its own finalize button */}
            {!isReview && (
              <CardFooter className="flex items-center justify-between gap-2 border-t border-border pt-4">
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={onBack}
                  disabled={isFirst || isSubmitting}
                >
                  <ArrowLeft className="size-3.5" />
                  Back
                </Button>

                <div className="flex items-center gap-2">
                  {question.allow_skip && (
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={onSkip}
                      disabled={isSubmitting}
                    >
                      <SkipForward className="size-3.5" />
                      Skip
                    </Button>
                  )}
                  <Button
                    type="submit"
                    size="sm"
                    disabled={
                      isSubmitting ||
                      (question.required && (value === null || value === "" || value === undefined))
                    }
                  >
                    {isSubmitting ? (
                      <Loader2 className="size-4 animate-spin" />
                    ) : (
                      <>
                        Next
                        <ArrowRight className="size-3.5" />
                      </>
                    )}
                  </Button>
                </div>
              </CardFooter>
            )}
          </Card>
        </form>
      </motion.div>
    </AnimatePresence>
  );
}
