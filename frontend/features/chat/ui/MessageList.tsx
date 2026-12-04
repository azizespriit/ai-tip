"use client";

import * as React from "react";
import {
  Bot,
  User,
  Copy,
  Check,
  RotateCcw,
  ThumbsUp,
  ThumbsDown,
  FileText,
  Shield,
  Server,
} from "lucide-react";
import { AnimatePresence, motion } from "motion/react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { toast } from "sonner";

import type { ChatMessage, ChatSource } from "../types";

/* ── Props ────────────────────────────────────────────────────────── */

interface MessageListProps {
  messages: ChatMessage[];
  streamingContent: string;
  streamingStatus?: string | null;
  isStreaming: boolean;
  onViewSources?: (sources: ChatSource[]) => void;
  onRegenerate?: () => void;
}

/* ── Stage labels ───────────────────────────────────────────────── */

const STAGE_LABELS: Record<string, string> = {
  reformulation: "Analyzing question…",
  retrieval: "Searching documents…",
  reranking: "Ranking results…",
  generation: "Generating answer…",
};

/* ── MessageList ──────────────────────────────────────────────────── */

export function MessageList({
  messages,
  streamingContent,
  streamingStatus,
  isStreaming,
  onViewSources,
  onRegenerate,
}: MessageListProps) {
  const bottomRef = React.useRef<HTMLDivElement>(null);

  React.useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length, streamingContent]);

  return (
    <div className="min-h-0 flex-1 overflow-y-auto scroll-smooth">
      <div
        className="mx-auto flex w-full max-w-3xl flex-col gap-1 px-6 py-6"
        role="log"
        aria-label="Chat messages"
        aria-live="polite"
        aria-relevant="additions"
      >
        <AnimatePresence initial={false}>
          {messages.map((msg, idx) => (
            <motion.div
              key={msg.id}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.25, ease: "easeOut" }}
            >
              <MessageBubble
                message={msg}
                onViewSources={onViewSources}
                onRegenerate={onRegenerate}
                isLast={idx === messages.length - 1 && msg.role === "assistant"}
              />
            </motion.div>
          ))}
        </AnimatePresence>

        {/* Streaming: RAG pipeline progress or thinking dots */}
        {isStreaming && !streamingContent && (
          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            className="flex gap-3 py-3"
          >
            <BotAvatar />
            <div className="flex items-center gap-2 rounded-2xl bg-muted/60 px-4 py-3">
              <span className="inline-block h-2 w-2 animate-bounce rounded-full bg-primary/60 [animation-delay:0ms]" />
              <span className="inline-block h-2 w-2 animate-bounce rounded-full bg-primary/60 [animation-delay:150ms]" />
              <span className="inline-block h-2 w-2 animate-bounce rounded-full bg-primary/60 [animation-delay:300ms]" />
              {streamingStatus && (
                <span className="ml-1 text-xs text-muted-foreground">
                  {STAGE_LABELS[streamingStatus] ?? streamingStatus}
                </span>
              )}
            </div>
          </motion.div>
        )}

        {/* Streaming: live text */}
        {isStreaming && streamingContent && (
          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            className="flex gap-3 py-3"
          >
            <BotAvatar />
            <div className="min-w-0 max-w-[85%] space-y-2">
              <div className="rounded-2xl rounded-tl-md bg-muted/60 px-4 py-3">
                <div className="prose prose-sm dark:prose-invert max-w-none text-sm leading-relaxed whitespace-pre-wrap">
                  {streamingContent}
                  <span className="ml-0.5 inline-block h-4 w-0.75 animate-pulse rounded-full bg-primary/60" />
                </div>
              </div>
            </div>
          </motion.div>
        )}

        <div ref={bottomRef} />
      </div>
    </div>
  );
}

/* ── MessageBubble ────────────────────────────────────────────────── */

function MessageBubble({
  message,
  onViewSources,
  onRegenerate,
  isLast,
}: {
  message: ChatMessage;
  onViewSources?: (sources: ChatSource[]) => void;
  onRegenerate?: () => void;
  isLast: boolean;
}) {
  const isUser = message.role === "user";
  const [copied, setCopied] = React.useState(false);
  const [feedback, setFeedback] = React.useState<"up" | "down" | null>(null);

  const handleCopy = async () => {
    await navigator.clipboard.writeText(message.content);
    setCopied(true);
    toast.success("Copied to clipboard");
    setTimeout(() => setCopied(false), 2000);
  };

  const timestamp = React.useMemo(() => {
    const d = new Date(message.created_at);
    return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  }, [message.created_at]);

  if (isUser) {
    return (
      <div className="flex flex-row-reverse gap-3 py-3">
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground">
          <User className="h-4 w-4" />
        </div>
        <div className="min-w-0 max-w-[80%]">
          <div className="rounded-2xl rounded-tr-md bg-primary px-4 py-3 text-sm leading-relaxed text-primary-foreground whitespace-pre-wrap">
            {message.content}
          </div>
          <p className="mt-1 text-right text-[10px] text-muted-foreground">
            {timestamp}
          </p>
        </div>
      </div>
    );
  }

  // Assistant message
  const hasSources = message.sources_json && message.sources_json.length > 0;

  return (
    <div className="group flex gap-3 py-3">
      <BotAvatar />
      <div className="min-w-0 max-w-[85%] space-y-2">
        <div className="rounded-2xl rounded-tl-md bg-muted/60 px-4 py-3">
          <div className="prose prose-sm dark:prose-invert max-w-none text-sm leading-relaxed whitespace-pre-wrap">
            {message.content}
          </div>
        </div>

        {/* Source badges */}
        {hasSources && (
          <SourceBadges
            sources={message.sources_json!}
            onViewAll={() => onViewSources?.(message.sources_json!)}
          />
        )}

        {/* Action bar */}
        <div className="flex items-center gap-1 opacity-0 transition-opacity duration-200 group-hover:opacity-100 focus-within:opacity-100">
          <TooltipProvider delayDuration={200}>
            <Tooltip>
              <TooltipTrigger asChild>
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-7 w-7 text-muted-foreground hover:text-foreground"
                  onClick={handleCopy}
                  aria-label="Copy message"
                >
                  {copied ? (
                    <Check className="h-3.5 w-3.5 text-green-500" />
                  ) : (
                    <Copy className="h-3.5 w-3.5" />
                  )}
                </Button>
              </TooltipTrigger>
              <TooltipContent>Copy</TooltipContent>
            </Tooltip>

            {isLast && onRegenerate && (
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-7 w-7 text-muted-foreground hover:text-foreground"
                    onClick={onRegenerate}
                    aria-label="Regenerate response"
                  >
                    <RotateCcw className="h-3.5 w-3.5" />
                  </Button>
                </TooltipTrigger>
                <TooltipContent>Regenerate</TooltipContent>
              </Tooltip>
            )}

            <Tooltip>
              <TooltipTrigger asChild>
                <Button
                  variant="ghost"
                  size="icon"
                  className={`h-7 w-7 ${feedback === "up" ? "text-green-500" : "text-muted-foreground hover:text-foreground"}`}
                  onClick={() => setFeedback(feedback === "up" ? null : "up")}
                  aria-label="Good response"
                  aria-pressed={feedback === "up"}
                >
                  <ThumbsUp className="h-3.5 w-3.5" />
                </Button>
              </TooltipTrigger>
              <TooltipContent>Good response</TooltipContent>
            </Tooltip>

            <Tooltip>
              <TooltipTrigger asChild>
                <Button
                  variant="ghost"
                  size="icon"
                  className={`h-7 w-7 ${feedback === "down" ? "text-destructive" : "text-muted-foreground hover:text-foreground"}`}
                  onClick={() =>
                    setFeedback(feedback === "down" ? null : "down")
                  }
                  aria-label="Bad response"
                  aria-pressed={feedback === "down"}
                >
                  <ThumbsDown className="h-3.5 w-3.5" />
                </Button>
              </TooltipTrigger>
              <TooltipContent>Bad response</TooltipContent>
            </Tooltip>
          </TooltipProvider>

          <span className="ml-2 text-[10px] text-muted-foreground">
            {timestamp}
          </span>
        </div>
      </div>
    </div>
  );
}

/* ── BotAvatar ────────────────────────────────────────────────────── */

function BotAvatar() {
  return (
    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary/10">
      <Bot className="h-4 w-4 text-primary" />
    </div>
  );
}

/* ── SourceBadges ─────────────────────────────────────────────────── */

function SourceBadges({
  sources,
  onViewAll,
}: {
  sources: ChatSource[];
  onViewAll?: () => void;
}) {
  const topSources = sources.slice(0, 3);

  return (
    <TooltipProvider delayDuration={200}>
      <div className="flex flex-wrap items-center gap-1.5">
        {topSources.map((src, i) => {
          const icon = src.zone ? (
            <Shield className="mr-1 h-3 w-3" />
          ) : src.asset ? (
            <Server className="mr-1 h-3 w-3" />
          ) : (
            <FileText className="mr-1 h-3 w-3" />
          );

          const label =
            src.section ?? src.zone ?? src.asset ?? `Source ${i + 1}`;

          return (
            <Tooltip key={i}>
              <TooltipTrigger asChild>
                <Badge
                  variant="secondary"
                  className="cursor-help gap-0 rounded-full px-2.5 py-0.5 text-[10px] font-normal"
                >
                  {icon}
                  <span className="max-w-30 truncate">{label}</span>
                </Badge>
              </TooltipTrigger>
              <TooltipContent side="top" className="max-w-62.5 text-xs">
                <div className="space-y-0.5">
                  <p className="font-medium">{label}</p>
                  {src.zone && (
                    <p>
                      Zone: {src.zone}{" "}
                      {src.zone_type ? `(${src.zone_type})` : ""}
                    </p>
                  )}
                  {src.asset && (
                    <p>
                      Asset: {src.asset}{" "}
                      {src.asset_type ? `[${src.asset_type}]` : ""}
                    </p>
                  )}
                  {src.criticality && <p>Criticality: {src.criticality}</p>}
                  <p>Relevance: {Math.round(src.score * 100)}%</p>
                </div>
              </TooltipContent>
            </Tooltip>
          );
        })}

        {sources.length > 3 && onViewAll && (
          <Button
            variant="ghost"
            size="sm"
            className="h-5 px-2 text-[10px] text-muted-foreground"
            onClick={onViewAll}
          >
            +{sources.length - 3} more
          </Button>
        )}
      </div>
    </TooltipProvider>
  );
}
