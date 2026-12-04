"use client";

import * as React from "react";
import { Plus, Trash2, MessageSquare, Loader2, Search, X } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";

import type { ChatSession } from "../types";

/* ── helpers ──────────────────────────────────────────────────────── */

function dateGroup(iso: string): string {
  const d = new Date(iso);
  const now = new Date();
  const diffMs = now.getTime() - d.getTime();
  const diffDays = Math.floor(diffMs / 86_400_000);
  if (diffDays === 0) return "Today";
  if (diffDays === 1) return "Yesterday";
  if (diffDays <= 7) return "This week";
  if (diffDays <= 30) return "This month";
  return "Older";
}

/* ── Props ────────────────────────────────────────────────────────── */

interface SessionSidebarProps {
  sessions: ChatSession[];
  activeSessionId: string | null;
  isLoading: boolean;
  onSelect: (id: string) => void;
  onCreate: () => void;
  onDelete: (id: string) => void;
  isCreating: boolean;
  onClose?: () => void;
}

/* ── SessionSidebar ───────────────────────────────────────────────── */

export function SessionSidebar({
  sessions,
  activeSessionId,
  isLoading,
  onSelect,
  onCreate,
  onDelete,
  isCreating,
  onClose,
}: SessionSidebarProps) {
  const [search, setSearch] = React.useState("");

  const filtered = React.useMemo(() => {
    if (!search) return sessions;
    const q = search.toLowerCase();
    return sessions.filter(
      (s) =>
        s.title?.toLowerCase().includes(q) ||
        s.last_message_preview?.toLowerCase().includes(q),
    );
  }, [sessions, search]);

  /* Group sessions by date */
  const groups = React.useMemo(() => {
    const map = new Map<string, ChatSession[]>();
    for (const s of filtered) {
      const label = dateGroup(s.updated_at ?? s.created_at);
      const arr = map.get(label);
      if (arr) arr.push(s);
      else map.set(label, [s]);
    }
    return map;
  }, [filtered]);

  return (
    <div className="flex h-full flex-col bg-muted/30">
      {/* Header */}
      <div className="flex items-center justify-between px-3 py-3">
        <h2 className="text-sm font-semibold">Conversations</h2>
        <div className="flex items-center gap-1">
          <Button
            size="sm"
            variant="ghost"
            onClick={onCreate}
            disabled={isCreating}
            aria-label="New conversation"
            className="h-8 w-8 p-0"
          >
            {isCreating ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Plus className="h-4 w-4" />
            )}
          </Button>
          {onClose && (
            <Button
              size="sm"
              variant="ghost"
              onClick={onClose}
              aria-label="Close sidebar"
              className="h-8 w-8 p-0 md:hidden"
            >
              <X className="h-4 w-4" />
            </Button>
          )}
        </div>
      </div>

      {/* Search */}
      <div className="px-3 pb-2">
        <div className="relative">
          <Search className="absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted-foreground/60" />
          <Input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search conversations…"
            className="h-8 pl-8 text-xs"
            aria-label="Search conversations"
          />
        </div>
      </div>

      <Separator />

      {/* Session list */}
      <div className="flex-1 overflow-y-auto">
        {isLoading ? (
          <div className="space-y-2 p-3">
            {Array.from({ length: 4 }).map((_, i) => (
              <Skeleton key={i} className="h-12 w-full rounded-lg" />
            ))}
          </div>
        ) : filtered.length === 0 ? (
          <p className="p-4 text-center text-xs text-muted-foreground">
            {search ? "No matching conversations" : "No conversations yet"}
          </p>
        ) : (
          <div className="flex flex-col gap-0.5 p-2">
            {Array.from(groups.entries()).map(([label, items]) => (
              <div key={label}>
                <p className="px-2 pt-3 pb-1 text-[10px] font-medium tracking-wider text-muted-foreground/60 uppercase">
                  {label}
                </p>
                {items.map((s) => (
                  <SessionItem
                    key={s.id}
                    session={s}
                    isActive={s.id === activeSessionId}
                    onSelect={onSelect}
                    onDelete={onDelete}
                  />
                ))}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

/* ── SessionItem ──────────────────────────────────────────────────── */

function SessionItem({
  session,
  isActive,
  onSelect,
  onDelete,
}: {
  session: ChatSession;
  isActive: boolean;
  onSelect: (id: string) => void;
  onDelete: (id: string) => void;
}) {
  return (
    <div
      className={`group flex cursor-pointer items-start gap-2 overflow-hidden rounded-lg px-2.5 py-2 text-sm transition-colors ${
        isActive
          ? "bg-primary/10 text-foreground"
          : "text-muted-foreground hover:bg-accent/50 hover:text-foreground"
      }`}
      onClick={() => onSelect(session.id)}
      onKeyDown={(e) => e.key === "Enter" && onSelect(session.id)}
      role="button"
      tabIndex={0}
    >
      <MessageSquare className="mt-0.5 h-3.5 w-3.5 shrink-0" />
      <div className="min-w-0 flex-1">
        <span className="line-clamp-2 break-words text-[13px] font-medium leading-snug">
          {session.title ?? "New chat"}
        </span>
        {session.last_message_preview && (
          <span className="mt-0.5 block truncate text-[11px] opacity-60">
            {session.last_message_preview}
          </span>
        )}
      </div>
      <AlertDialog>
        <AlertDialogTrigger asChild>
          <Button
            size="icon"
            variant="ghost"
            className="mt-0.5 h-6 w-6 shrink-0 text-muted-foreground/30 transition-colors hover:text-destructive hover:bg-destructive/10"
            onClick={(e) => e.stopPropagation()}
            aria-label="Delete conversation"
          >
            <Trash2 className="h-3.5 w-3.5" />
          </Button>
        </AlertDialogTrigger>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete conversation?</AlertDialogTitle>
            <AlertDialogDescription>
              This will permanently delete this conversation and all its
              messages.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={() => onDelete(session.id)}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
