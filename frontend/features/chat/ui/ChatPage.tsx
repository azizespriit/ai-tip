"use client";

import * as React from "react";
import { Bot, PanelLeftClose, PanelLeft } from "lucide-react";
import { toast } from "sonner";
import { AnimatePresence, motion } from "motion/react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";

import { useIsMobile } from "@/hooks/use-mobile";
import { useMyArchitecture } from "@/features/architecture/hooks";
import {
  useChatHealth,
  useChatSessions,
  useChatSessionMessages,
  useChatTelemetry,
  useCreateChatSession,
  useDeleteChatSession,
} from "../hooks";
import { streamMessage } from "../api";
import type { ChatMessage, ChatSource } from "../types";

import { SessionSidebar } from "./SessionSidebar";
import { MessageList } from "./MessageList";
import { ChatInput } from "./ChatInput";
import { NoArchitectureGuard } from "./NoArchitectureGuard";
import { WelcomeScreen } from "./WelcomeScreen";
import { SourcesPanel } from "./SourcesPanel";

/* ── Suggested prompts for empty sessions ─────────────────────────── */
const SUGGESTED_PROMPTS = [
  "What are the main security zones in my architecture?",
  "Which assets have the highest criticality?",
  "What services are exposed to the internet?",
  "Describe the network flow between DMZ and internal zones",
];

export function ChatPage() {
  const isMobile = useIsMobile();
  const architecture = useMyArchitecture();
  const chatHealth = useChatHealth();
  const sessions = useChatSessions();
  const telemetry = useChatTelemetry(true);
  const createSession = useCreateChatSession();
  const deleteSession = useDeleteChatSession();

  const [activeSessionId, setActiveSessionId] = React.useState<string | null>(
    null,
  );
  const [streamingContent, setStreamingContent] = React.useState("");
  const [streamingStatus, setStreamingStatus] = React.useState<string | null>(
    null,
  );
  const [isStreaming, setIsStreaming] = React.useState(false);
  const [localMessages, setLocalMessages] = React.useState<ChatMessage[]>([]);
  const [sidebarOpen, setSidebarOpen] = React.useState(!isMobile);
  const [sourcesOpen, setSourcesOpen] = React.useState(false);
  const [activeSources, setActiveSources] = React.useState<ChatSource[]>([]);
  const abortRef = React.useRef<AbortController | null>(null);

  const session = useChatSessionMessages(activeSessionId);
  const activeSession = React.useMemo(
    () => sessions.data?.find((item) => item.id === activeSessionId) ?? null,
    [activeSessionId, sessions.data],
  );

  // Close sidebar on mobile by default
  React.useEffect(() => {
    if (isMobile) setSidebarOpen(false);
  }, [isMobile]);

  // Clear local state when switching sessions
  React.useEffect(() => {
    setLocalMessages([]);
    setStreamingContent("");
    setStreamingStatus(null);
    setSourcesOpen(false);
    setActiveSources([]);
  }, [activeSessionId]);

  // Sync local messages from fetched session data
  React.useEffect(() => {
    if (session.data?.items && !isStreaming) {
      setLocalMessages(session.data.items);
    }
  }, [session.data?.items, isStreaming]);

  // Architecture not loaded yet
  if (architecture.isLoading) {
    return (
      <div className="flex h-full items-center justify-center">
        <Skeleton className="h-40 w-80 rounded-xl" />
      </div>
    );
  }

  // No architecture uploaded — redirect guard
  if (
    architecture.isError ||
    !architecture.data ||
    !architecture.data.profile
  ) {
    return <NoArchitectureGuard />;
  }

  const handleCreateSession = () => {
    createSession.mutate(undefined, {
      onSuccess: (newSession) => {
        setActiveSessionId(newSession.id);
        setLocalMessages([]);
        if (isMobile) setSidebarOpen(false);
      },
      onError: (err) => {
        toast.error(
          err instanceof Error ? err.message : "Failed to create session",
        );
      },
    });
  };

  const handleDeleteSession = (id: string) => {
    deleteSession.mutate(id, {
      onSuccess: () => {
        if (activeSessionId === id) {
          setActiveSessionId(null);
          setLocalMessages([]);
        }
        toast.success("Session deleted");
      },
      onError: () => toast.error("Failed to delete session"),
    });
  };

  const handleSendMessage = (content: string) => {
    if (!activeSessionId || isStreaming) return;

    // Optimistically add user message
    const tempUserMsg: ChatMessage = {
      id: `temp-${Date.now()}`,
      session_id: activeSessionId,
      role: "user",
      content,
      sources_json: null,
      token_count: null,
      status: "completed",
      run_id: null,
      failure_code: null,
      latency_ms: null,
      created_at: new Date().toISOString(),
    };
    setLocalMessages((prev) => [...prev, tempUserMsg]);
    setStreamingContent("");
    setStreamingStatus(null);
    setIsStreaming(true);

    let collectedText = "";
    let collectedSources: ChatSource[] = [];

    const controller = streamMessage(activeSessionId, content, {
      onStatus: (data) => {
        setStreamingStatus(data.stage);
      },
      onToken: (token) => {
        setStreamingStatus(null);
        collectedText += token;
        setStreamingContent(collectedText);
      },
      onSources: (sources) => {
        collectedSources = sources;
      },
      onDone: () => {
        const assistantMsg: ChatMessage = {
          id: `temp-resp-${Date.now()}`,
          session_id: activeSessionId,
          role: "assistant",
          content: collectedText,
          sources_json: collectedSources.length > 0 ? collectedSources : null,
          token_count: null,
          status: "completed",
          run_id: null,
          failure_code: null,
          latency_ms: null,
          created_at: new Date().toISOString(),
        };
        setLocalMessages((prev) => [...prev, assistantMsg]);
        setStreamingContent("");
        setStreamingStatus(null);
        setIsStreaming(false);
        session.refetch();
        sessions.refetch();
      },
      onError: (err) => {
        setIsStreaming(false);
        setStreamingContent("");
        setStreamingStatus(null);
        toast.error(
          err instanceof Error
            ? err.message
            : "Failed to get response from assistant",
        );
      },
    });

    abortRef.current = controller;
  };

  const handleViewSources = (sources: ChatSource[]) => {
    setActiveSources(sources);
    setSourcesOpen(true);
  };

  const handleSuggestedPrompt = (prompt: string) => {
    if (!activeSessionId) {
      // Create session first, then send
      createSession.mutate(undefined, {
        onSuccess: (newSession) => {
          setActiveSessionId(newSession.id);
          setLocalMessages([]);
          // Defer send to next tick so activeSessionId is set
          setTimeout(() => {
            handleSendMessageDirect(newSession.id, prompt);
          }, 0);
        },
      });
    } else {
      handleSendMessage(prompt);
    }
  };

  /** Send message with explicit session ID (for newly created sessions) */
  const handleSendMessageDirect = (sessionId: string, content: string) => {
    if (isStreaming) return;

    const tempUserMsg: ChatMessage = {
      id: `temp-${Date.now()}`,
      session_id: sessionId,
      role: "user",
      content,
      sources_json: null,
      token_count: null,
      status: "completed",
      run_id: null,
      failure_code: null,
      latency_ms: null,
      created_at: new Date().toISOString(),
    };
    setLocalMessages((prev) => [...prev, tempUserMsg]);
    setStreamingContent("");
    setStreamingStatus(null);
    setIsStreaming(true);

    let collectedText = "";
    let collectedSources: ChatSource[] = [];

    const controller = streamMessage(sessionId, content, {
      onStatus: (data) => {
        setStreamingStatus(data.stage);
      },
      onToken: (token) => {
        setStreamingStatus(null);
        collectedText += token;
        setStreamingContent(collectedText);
      },
      onSources: (sources) => {
        collectedSources = sources;
      },
      onDone: () => {
        const assistantMsg: ChatMessage = {
          id: `temp-resp-${Date.now()}`,
          session_id: sessionId,
          role: "assistant",
          content: collectedText,
          sources_json: collectedSources.length > 0 ? collectedSources : null,
          token_count: null,
          status: "completed",
          run_id: null,
          failure_code: null,
          latency_ms: null,
          created_at: new Date().toISOString(),
        };
        setLocalMessages((prev) => [...prev, assistantMsg]);
        setStreamingContent("");
        setStreamingStatus(null);
        setIsStreaming(false);
        session.refetch();
        sessions.refetch();
      },
      onError: (err) => {
        setIsStreaming(false);
        setStreamingContent("");
        setStreamingStatus(null);
        toast.error(
          err instanceof Error
            ? err.message
            : "Failed to get response from assistant",
        );
      },
    });

    abortRef.current = controller;
  };

  const hasMessages = localMessages.length > 0 || isStreaming;

  return (
    <TooltipProvider delayDuration={300}>
      <div className="relative flex h-full overflow-hidden">
        {/* ── Sidebar ──────────────────────────────────────────────── */}
        <AnimatePresence mode="wait">
          {sidebarOpen && (
            <>
              {/* Mobile overlay backdrop */}
              {isMobile && (
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  className="absolute inset-0 z-20 bg-black/40"
                  onClick={() => setSidebarOpen(false)}
                  aria-hidden
                />
              )}
              <motion.div
                initial={{ width: 0, opacity: 0 }}
                animate={{ width: isMobile ? 300 : 280, opacity: 1 }}
                exit={{ width: 0, opacity: 0 }}
                transition={{ duration: 0.2, ease: "easeInOut" }}
                className={`shrink-0 overflow-hidden border-r border-border ${
                  isMobile
                    ? "absolute inset-y-0 left-0 z-30 bg-background shadow-xl"
                    : ""
                }`}
              >
                <SessionSidebar
                  sessions={sessions.data ?? []}
                  activeSessionId={activeSessionId}
                  isLoading={sessions.isLoading}
                  onSelect={(id) => {
                    setActiveSessionId(id);
                    if (isMobile) setSidebarOpen(false);
                  }}
                  onCreate={handleCreateSession}
                  onDelete={handleDeleteSession}
                  isCreating={createSession.isPending}
                  onClose={() => setSidebarOpen(false)}
                />
              </motion.div>
            </>
          )}
        </AnimatePresence>

        {/* ── Main Chat Area ───────────────────────────────────────── */}
        <div className="flex min-w-0 flex-1 flex-col bg-background">
          {/* Topbar */}
          <div className="flex h-12 shrink-0 items-center gap-2 border-b border-border px-3">
            <Tooltip>
              <TooltipTrigger asChild>
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-8 w-8 shrink-0"
                  onClick={() => setSidebarOpen(!sidebarOpen)}
                  aria-label={sidebarOpen ? "Close sidebar" : "Open sidebar"}
                >
                  {sidebarOpen ? (
                    <PanelLeftClose className="h-4 w-4" />
                  ) : (
                    <PanelLeft className="h-4 w-4" />
                  )}
                </Button>
              </TooltipTrigger>
              <TooltipContent side="right">
                {sidebarOpen ? "Close sidebar" : "Open sidebar"}
              </TooltipContent>
            </Tooltip>

            <div className="flex shrink-0 items-center gap-2">
              <div className="flex h-6 w-6 items-center justify-center rounded-md bg-primary/10">
                <Bot className="h-3.5 w-3.5 text-primary" />
              </div>
              <span className="text-sm font-medium">
                Architecture Assistant
              </span>
            </div>

            {activeSessionId && activeSession?.title && (
              <Tooltip>
                <TooltipTrigger asChild>
                  <span className="min-w-0 flex-1 truncate text-xs text-muted-foreground">
                    — {activeSession.title}
                  </span>
                </TooltipTrigger>
                <TooltipContent side="bottom" className="max-w-80">
                  {activeSession.title}
                </TooltipContent>
              </Tooltip>
            )}
            <Tooltip>
              <TooltipTrigger asChild>
                <Badge
                  variant={
                    chatHealth.data?.status === "healthy"
                      ? "secondary"
                      : "destructive"
                  }
                  className="ml-auto text-[10px]"
                >
                  {chatHealth.data?.status === "healthy"
                    ? "RAG healthy"
                    : "RAG degraded"}
                </Badge>
              </TooltipTrigger>
              <TooltipContent side="bottom" className="max-w-80">
                <div className="space-y-1 text-xs">
                  <p className="font-medium">Dependency health</p>
                  <p>
                    embedding: {chatHealth.data?.checks.embedding ?? "unknown"}{" "}
                    | reranker: {chatHealth.data?.checks.reranker ?? "unknown"}{" "}
                    | llm: {chatHealth.data?.checks.llm ?? "unknown"}
                  </p>
                  <p>
                    telemetry events:{" "}
                    {Object.values(telemetry.data?.metrics ?? {}).reduce(
                      (sum, value) => sum + value,
                      0,
                    )}
                  </p>
                </div>
              </TooltipContent>
            </Tooltip>
          </div>

          {/* Messages or Welcome */}
          {activeSessionId ? (
            <div className="flex min-h-0 flex-1">
              <div className="flex min-h-0 min-w-0 flex-1 flex-col">
                {session.isLoading ? (
                  <div className="flex-1 space-y-4 p-6">
                    {Array.from({ length: 4 }).map((_, i) => (
                      <div
                        key={i}
                        className={`flex gap-3 ${i % 2 === 0 ? "" : "flex-row-reverse"}`}
                      >
                        <Skeleton className="h-8 w-8 shrink-0 rounded-full" />
                        <Skeleton
                          className={`h-16 rounded-xl ${i % 2 === 0 ? "w-3/5" : "w-2/5"}`}
                        />
                      </div>
                    ))}
                  </div>
                ) : !hasMessages ? (
                  <WelcomeScreen
                    prompts={SUGGESTED_PROMPTS}
                    onSelectPrompt={handleSendMessage}
                  />
                ) : (
                  <MessageList
                    messages={localMessages}
                    streamingContent={streamingContent}
                    streamingStatus={streamingStatus}
                    isStreaming={isStreaming}
                    onViewSources={handleViewSources}
                    onRegenerate={() => {
                      // Find last user message and resend
                      const lastUser = [...localMessages]
                        .reverse()
                        .find((m) => m.role === "user");
                      if (lastUser) handleSendMessage(lastUser.content);
                    }}
                  />
                )}

                <ChatInput
                  onSend={handleSendMessage}
                  disabled={isStreaming}
                  suggestedPrompts={
                    !hasMessages ? SUGGESTED_PROMPTS : undefined
                  }
                  onSuggestedPrompt={handleSuggestedPrompt}
                />
              </div>

              {/* ── Sources Panel (desktop) ──────────────────────── */}
              <AnimatePresence>
                {sourcesOpen && !isMobile && (
                  <motion.div
                    initial={{ width: 0, opacity: 0 }}
                    animate={{ width: 320, opacity: 1 }}
                    exit={{ width: 0, opacity: 0 }}
                    transition={{ duration: 0.2, ease: "easeInOut" }}
                    className="shrink-0 overflow-hidden border-l border-border"
                  >
                    <SourcesPanel
                      sources={activeSources}
                      onClose={() => setSourcesOpen(false)}
                    />
                  </motion.div>
                )}
              </AnimatePresence>

              {/* ── Sources Sheet (mobile) ──────────────────────── */}
              {isMobile && (
                <Sheet open={sourcesOpen} onOpenChange={setSourcesOpen}>
                  <SheetContent side="right" className="w-80 p-0">
                    <SheetHeader className="sr-only">
                      <SheetTitle>Sources</SheetTitle>
                    </SheetHeader>
                    <SourcesPanel
                      sources={activeSources}
                      onClose={() => setSourcesOpen(false)}
                    />
                  </SheetContent>
                </Sheet>
              )}
            </div>
          ) : (
            <WelcomeScreen
              prompts={SUGGESTED_PROMPTS}
              onSelectPrompt={(p: string) => handleSuggestedPrompt(p)}
              showCreateHint
            />
          )}
        </div>
      </div>
    </TooltipProvider>
  );
}
