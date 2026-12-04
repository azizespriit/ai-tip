"use client";

import * as React from "react";
import { motion } from "motion/react";
import { Plus, Loader2, FileText, CheckCircle2 } from "lucide-react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { fadeIn, easeSlow } from "@/lib/motion";
import {
  useBuilderSession,
  useCreateBuilderSession,
  useSubmitAnswer,
  useGoBack,
  useFinalize,
} from "../hooks";
import type { BuilderSessionResponse, FinalizeResponse } from "../types";
import { BuilderProgressHeader } from "./BuilderProgressHeader";
import { BuilderQuestionCard } from "./BuilderQuestionCard";
import { DocumentPreviewPanel } from "./DocumentPreviewPanel";

export function DocumentBuilderPage() {
  const router = useRouter();
  const [sessionId, setSessionId] = React.useState<string | null>(null);
  const [finalized, setFinalized] = React.useState<FinalizeResponse | null>(
    null,
  );

  const { data: session, isLoading: isSessionLoading } =
    useBuilderSession(sessionId);
  const createSession = useCreateBuilderSession();

  async function handleCreate() {
    try {
      const newSession = await createSession.mutateAsync();
      setSessionId(newSession.id);
      setFinalized(null);
    } catch {
      toast.error("Failed to create builder session");
    }
  }

  // Landing state — no active session
  if (!sessionId) {
    return (
      <div className="flex h-full items-center justify-center p-8">
        <motion.div
          variants={fadeIn}
          initial="initial"
          animate="animate"
          transition={easeSlow}
          className="flex max-w-md flex-col items-center gap-6 text-center"
        >
          <div className="rounded-2xl border border-border/60 bg-muted/30 p-6 dark:bg-muted/10">
            <FileText className="size-12 text-primary/60" />
          </div>
          <div className="space-y-2">
            <h1 className="text-xl font-semibold tracking-tight">
              Build Your Document
            </h1>
            <p className="text-sm text-muted-foreground max-w-sm">
              Create an architecture document through a guided questionnaire.
              Your answers build a structured document that powers the RAG
              chatbot.
            </p>
          </div>
          <Button
            size="lg"
            onClick={handleCreate}
            disabled={createSession.isPending}
          >
            {createSession.isPending ? (
              <Loader2 className="size-4 animate-spin" />
            ) : (
              <Plus className="size-4" />
            )}
            Start New Document
          </Button>
        </motion.div>
      </div>
    );
  }

  // Finalized state
  if (finalized) {
    return (
      <div className="flex h-full items-center justify-center p-8">
        <motion.div
          variants={fadeIn}
          initial="initial"
          animate="animate"
          transition={easeSlow}
          className="flex max-w-md flex-col items-center gap-6 text-center"
        >
          <div className="rounded-2xl border border-emerald-500/30 bg-emerald-500/5 p-6 dark:bg-emerald-500/10">
            <CheckCircle2 className="size-12 text-emerald-500" />
          </div>
          <div className="space-y-2">
            <h1 className="text-xl font-semibold tracking-tight">
              Document Created
            </h1>
            <p className="text-sm text-muted-foreground">
              {finalized.message}
            </p>
          </div>
          <div className="flex gap-3">
            <Button
              variant="outline"
              onClick={() => {
                setSessionId(null);
                setFinalized(null);
              }}
            >
              Build Another
            </Button>
            <Button onClick={() => router.push("/dashboard/architecture")}>
              View Architecture
            </Button>
          </div>
        </motion.div>
      </div>
    );
  }

  // Loading state
  if (isSessionLoading || !session) {
    return (
      <div className="flex h-full items-center justify-center">
        <Loader2 className="size-6 animate-spin text-muted-foreground" />
      </div>
    );
  }

  return (
    <ActiveBuilderSession
      session={session}
      onFinalized={(result) => setFinalized(result)}
    />
  );
}

// ── Active session layout ──────────────────────────────────────────────────

function ActiveBuilderSession({
  session,
  onFinalized,
}: {
  session: BuilderSessionResponse;
  onFinalized: (result: FinalizeResponse) => void;
}) {
  const submitAnswer = useSubmitAnswer(session.id);
  const goBack = useGoBack(session.id);
  const finalize = useFinalize(session.id);

  async function handleSubmit(answer: any) {
    try {
      await submitAnswer.mutateAsync(answer);
    } catch {
      toast.error("Failed to submit answer");
    }
  }

  async function handleBack() {
    try {
      await goBack.mutateAsync();
    } catch {
      toast.error("Cannot go back further");
    }
  }

  async function handleFinalize() {
    try {
      const result = await finalize.mutateAsync();
      toast.success("Document finalized successfully!");
      onFinalized(result);
    } catch {
      toast.error("Finalization failed. Check that all sections are complete.");
    }
  }

  return (
    <div className="flex h-full">
      {/* Left panel — question flow */}
      <div className="flex flex-1 flex-col overflow-y-auto border-r border-border">
        <div className="sticky top-0 z-10 border-b border-border bg-background/95 backdrop-blur px-6 py-4">
          <BuilderProgressHeader progress={session.progress} />
        </div>

        <div className="flex-1 p-6">
          {session.current_question ? (
            <BuilderQuestionCard
              question={session.current_question}
              onAnswer={handleSubmit}
              onBack={handleBack}
              onSkip={() => handleSubmit(null)}
              isSubmitting={submitAnswer.isPending}
              isFirst={session.progress.current <= 1}
              previewSections={session.preview_sections}
              onFinalize={handleFinalize}
              isFinalizing={finalize.isPending}
            />
          ) : (
            <div className="flex h-full items-center justify-center text-sm text-muted-foreground">
              No more questions. Review and finalize your document.
            </div>
          )}
        </div>
      </div>

      {/* Right panel — live preview */}
      <div className="hidden w-95 shrink-0 lg:block">
        <DocumentPreviewPanel
          previewSections={session.preview_sections}
          progress={session.progress}
        />
      </div>
    </div>
  );
}
