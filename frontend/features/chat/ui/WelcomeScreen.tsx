"use client";

import { Bot, Sparkles } from "lucide-react";
import { motion } from "motion/react";

/* ── Props ────────────────────────────────────────────────────────── */

interface WelcomeScreenProps {
  prompts: string[];
  onSelectPrompt: (prompt: string) => void;
  showCreateHint?: boolean;
}

/* ── WelcomeScreen ────────────────────────────────────────────────── */

export function WelcomeScreen({
  prompts,
  onSelectPrompt,
  showCreateHint,
}: WelcomeScreenProps) {
  return (
    <div className="flex flex-1 flex-col items-center justify-center gap-6 px-6 py-12">
      {/* Avatar */}
      <motion.div
        initial={{ scale: 0.8, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        transition={{ duration: 0.4, ease: "easeOut" }}
        className="flex h-16 w-16 items-center justify-center rounded-2xl bg-primary/10"
      >
        <Bot className="h-8 w-8 text-primary" />
      </motion.div>

      {/* Heading */}
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.15, duration: 0.35 }}
        className="text-center"
      >
        <h2 className="text-xl font-semibold tracking-tight">
          Architecture Assistant
        </h2>
        <p className="mt-1 max-w-sm text-sm text-muted-foreground">
          {showCreateHint
            ? "Select or create a conversation to start chatting about your infrastructure."
            : "Ask questions about your uploaded architecture documents."}
        </p>
      </motion.div>

      {/* Suggested prompts */}
      {prompts.length > 0 && !showCreateHint && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3, duration: 0.35 }}
          className="grid w-full max-w-lg gap-2 sm:grid-cols-2"
        >
          {prompts.map((prompt) => (
            <button
              key={prompt}
              type="button"
              onClick={() => onSelectPrompt(prompt)}
              className="group flex items-start gap-2.5 rounded-xl border border-border bg-background p-3 text-left text-sm transition-colors hover:border-primary/30 hover:bg-primary/5"
            >
              <Sparkles className="mt-0.5 h-4 w-4 shrink-0 text-primary/50 transition-colors group-hover:text-primary" />
              <span className="text-muted-foreground transition-colors group-hover:text-foreground">
                {prompt}
              </span>
            </button>
          ))}
        </motion.div>
      )}
    </div>
  );
}
