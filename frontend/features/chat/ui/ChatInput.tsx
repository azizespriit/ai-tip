"use client";

import * as React from "react";
import { ArrowUp, Sparkles } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";

import { Button } from "@/components/ui/button";
import { Kbd } from "@/components/ui/kbd";

/* ── Props ────────────────────────────────────────────────────────── */

interface ChatInputProps {
  onSend: (content: string) => void;
  disabled: boolean;
  suggestedPrompts?: string[];
  onSuggestedPrompt?: (prompt: string) => void;
}

/* ── ChatInput ────────────────────────────────────────────────────── */

export function ChatInput({
  onSend,
  disabled,
  suggestedPrompts,
  onSuggestedPrompt,
}: ChatInputProps) {
  const [value, setValue] = React.useState("");
  const textareaRef = React.useRef<HTMLTextAreaElement>(null);

  /* Auto-resize textarea to content */
  React.useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
  }, [value]);

  const handleSubmit = () => {
    const trimmed = value.trim();
    if (!trimmed || disabled) return;
    onSend(trimmed);
    setValue("");
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }
    textareaRef.current?.focus();
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const showSuggestions =
    suggestedPrompts && suggestedPrompts.length > 0 && !value;

  return (
    <div className="border-t border-border bg-background/80 px-4 pb-4 pt-3 backdrop-blur-sm">
      {/* Suggested prompts */}
      <AnimatePresence>
        {showSuggestions && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.2 }}
            className="mb-3 flex flex-wrap gap-2 overflow-hidden"
          >
            {suggestedPrompts!.map((prompt) => (
              <button
                key={prompt}
                type="button"
                onClick={() => onSuggestedPrompt?.(prompt)}
                className="group flex items-center gap-1.5 rounded-full border border-border bg-background px-3 py-1.5 text-xs text-muted-foreground transition-colors hover:border-primary/30 hover:bg-primary/5 hover:text-foreground"
              >
                <Sparkles className="h-3 w-3 text-primary/60 transition-colors group-hover:text-primary" />
                {prompt}
              </button>
            ))}
          </motion.div>
        )}
      </AnimatePresence>

      {/* Input area */}
      <div className="flex items-end gap-2 rounded-2xl border border-border bg-muted/30 px-3 py-2 transition-colors focus-within:border-primary/40 focus-within:bg-background">
        <textarea
          ref={textareaRef}
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask about your architecture..."
          disabled={disabled}
          rows={1}
          className="max-h-40 min-h-6 flex-1 resize-none bg-transparent text-sm leading-6 outline-none placeholder:text-muted-foreground/60 disabled:cursor-not-allowed disabled:opacity-50"
          aria-label="Message input"
        />
        <Button
          size="icon"
          onClick={handleSubmit}
          disabled={disabled || !value.trim()}
          aria-label="Send message"
          className="h-8 w-8 shrink-0 rounded-xl"
        >
          <ArrowUp className="h-4 w-4" />
        </Button>
      </div>

      <p className="mt-2 flex items-center justify-center gap-1.5 text-[10px] text-muted-foreground/50">
        <Kbd>Enter</Kbd> to send · <Kbd>Shift + Enter</Kbd> for new line
      </p>
    </div>
  );
}
