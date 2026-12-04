"use client";

import * as React from "react";
import { format } from "date-fns";
import { motion, AnimatePresence } from "motion/react";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  ExternalLink,
  GitPullRequest,
  Loader2,
  Plus,
  RefreshCw,
  Ticket,
  XCircle,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { DataTableEmptyState } from "@/shared/ui/data-table";
import {
  pageVariants,
  pageTransition,
  cardVariants,
  staggerContainer,
  staggerContainerFast,
  tableRowVariants,
  fadeIn,
  slideInDown,
  slideInLeft,
  ease,
  easeSlow,
} from "@/lib/motion";

import { useTickets } from "../hooks";
import type { SeverityLabel, TicketFilters, TicketStatus } from "../types";
import { CreateTicketDialog } from "./CreateTicketDialog";

// ── Config ────────────────────────────────────────────────────

const SEVERITY_CONFIG: Record<SeverityLabel, { color: string; label: string; dot: string }> = {
  critical: { color: "bg-red-500/10 text-red-400 border-red-500/30",     label: "Critical",  dot: "bg-red-500" },
  high:     { color: "bg-orange-500/10 text-orange-400 border-orange-500/30", label: "High",  dot: "bg-orange-500" },
  medium:   { color: "bg-amber-500/10 text-amber-400 border-amber-500/30",    label: "Medium", dot: "bg-yellow-500" },
  low:      { color: "bg-emerald-500/10 text-emerald-400 border-emerald-500/30", label: "Low", dot: "bg-emerald-500" },
};

const STATUS_CONFIG: Record<TicketStatus, { color: string; label: string; icon: React.ReactNode }> = {
  open:         { color: "bg-blue-500/10 text-blue-400 border-blue-500/30",       label: "Open",         icon: <Clock className="size-3" /> },
  in_progress:  { color: "bg-indigo-500/10 text-indigo-400 border-indigo-500/30", label: "In Progress",  icon: <RefreshCw className="size-3 animate-spin" /> },
  review:       { color: "bg-purple-500/10 text-purple-400 border-purple-500/30", label: "Review",       icon: <GitPullRequest className="size-3" /> },
  resolved:     { color: "bg-emerald-500/10 text-emerald-400 border-emerald-500/30", label: "Resolved",  icon: <CheckCircle2 className="size-3" /> },
  closed:       { color: "bg-muted text-muted-foreground border-muted",           label: "Closed",       icon: <XCircle className="size-3" /> },
  pending_sync: { color: "bg-amber-500/10 text-amber-400 border-amber-500/30",    label: "Pending Sync", icon: <Clock className="size-3" /> },
};

const STATUSES: TicketStatus[] = ["open", "in_progress", "review", "resolved", "closed", "pending_sync"];

// ── Status summary strip ─────────────────────────────────────

function StatusSummaryStrip({ items }: { items: Array<{ status: TicketStatus }> }) {
  const counts = React.useMemo(() => {
    const m = new Map<TicketStatus, number>();
    for (const t of items) m.set(t.status, (m.get(t.status) ?? 0) + 1);
    return m;
  }, [items]);

  return (
    <motion.div
      variants={staggerContainerFast}
      initial="initial"
      animate="animate"
      className="grid grid-cols-3 gap-2 sm:grid-cols-6"
    >
      {STATUSES.map((s, i) => {
        const count = counts.get(s) ?? 0;
        const cfg = STATUS_CONFIG[s];
        return (
          <motion.div
            key={s}
            variants={cardVariants}
            whileHover="hover"
            transition={{ ...ease, delay: i * 0.05 }}
            className={`rounded-lg border px-3 py-2 text-center ${cfg.color}`}
          >
            <motion.p
              className="text-lg font-bold tabular-nums"
              initial={{ opacity: 0, scale: 0.5 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ type: "spring", stiffness: 400, damping: 20, delay: 0.2 + i * 0.05 }}
            >
              {count}
            </motion.p>
            <p className="text-[10px] font-medium">{cfg.label}</p>
          </motion.div>
        );
      })}
    </motion.div>
  );
}

// ── TicketsPage ───────────────────────────────────────────────

export function TicketsPage() {
  const [filters, setFilters] = React.useState<TicketFilters>({ page: 1, page_size: 20 });
  const [dialogOpen, setDialogOpen] = React.useState(false);

  const { data, isLoading, isError } = useTickets(filters);

  const handleStatusFilter = (value: string) => {
    setFilters((prev) => ({
      ...prev,
      status: value === "all" ? undefined : (value as TicketStatus),
      page: 1,
    }));
  };

  const handlePageChange = (page: number) => {
    setFilters((prev) => ({ ...prev, page }));
  };

  return (
    <motion.div
      variants={pageVariants}
      initial="initial"
      animate="animate"
      exit="exit"
      transition={pageTransition}
      className="flex flex-col gap-6"
    >
      {/* Header */}
      <motion.div
        variants={slideInDown}
        initial="initial"
        animate="animate"
        transition={easeSlow}
        className="flex items-start justify-between"
      >
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Tickets</h1>
          <p className="text-sm text-muted-foreground">
            Track incident-response tickets created from threat articles.
          </p>
        </div>
        <motion.div whileHover={{ scale: 1.03 }} whileTap={{ scale: 0.97 }}>
          <Button size="sm" onClick={() => setDialogOpen(true)}>
            <Plus className="mr-1.5 size-4" />
            New Ticket
          </Button>
        </motion.div>
      </motion.div>

      {/* Status strip — only when data loaded */}
      <AnimatePresence>
        {data && data.items.length > 0 && (
          <motion.div
            variants={fadeIn}
            initial="initial"
            animate="animate"
            exit="exit"
          >
            <StatusSummaryStrip items={data.items} />
          </motion.div>
        )}
      </AnimatePresence>

      {/* Filters */}
      <motion.div
        variants={slideInLeft}
        initial="initial"
        animate="animate"
        transition={{ ...ease, delay: 0.1 }}
      >
        <Card className="border border-border shadow-sm">
          <CardHeader className="border-b border-border/70 pb-3">
            <CardTitle className="text-sm">Filters</CardTitle>
          </CardHeader>
          <CardContent className="flex items-end gap-3 pt-4">
            <Select defaultValue="all" onValueChange={handleStatusFilter}>
              <SelectTrigger className="w-44">
                <SelectValue placeholder="Status" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All statuses</SelectItem>
                {STATUSES.map((s) => (
                  <SelectItem key={s} value={s}>
                    {STATUS_CONFIG[s].label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </CardContent>
        </Card>
      </motion.div>

      {/* Ticket Table */}
      <motion.div
        variants={fadeIn}
        initial="initial"
        animate="animate"
        transition={{ ...ease, delay: 0.18 }}
      >
        <Card className="border border-border shadow-sm">
          <CardHeader className="border-b border-border/70">
            <CardTitle className="text-sm">Ticket List</CardTitle>
            <CardDescription>{data?.total ?? 0} ticket(s) found</CardDescription>
          </CardHeader>
          <CardContent className="p-0">
            <AnimatePresence mode="wait">
              {isLoading ? (
                <motion.div
                  key="loading"
                  variants={fadeIn}
                  initial="initial"
                  animate="animate"
                  exit="exit"
                  className="flex items-center justify-center p-12"
                >
                  <Loader2 className="size-6 animate-spin text-muted-foreground" />
                </motion.div>
              ) : isError ? (
                <motion.div
                  key="error"
                  variants={fadeIn}
                  initial="initial"
                  animate="animate"
                  exit="exit"
                  className="flex flex-col items-center gap-2 p-12 text-center text-muted-foreground"
                >
                  <AlertTriangle className="size-8 text-destructive" />
                  <p className="text-sm">Failed to load tickets.</p>
                  <p className="text-xs">The tickets endpoint may not be implemented yet.</p>
                </motion.div>
              ) : !data?.items.length ? (
                <motion.div
                  key="empty"
                  variants={fadeIn}
                  initial="initial"
                  animate="animate"
                  exit="exit"
                >
                  <DataTableEmptyState
                    badgeLabel="Incident Tickets"
                    title="No tickets found"
                    description="No incident response tickets are currently linked to your workspace. Start from Threat Radar to create and track remediation workflows."
                    actionLabel="Open Threat Radar"
                    actionHref="/dashboard/threats"
                    actionIcon={Ticket}
                    className="p-5 md:p-6"
                  />
                </motion.div>
              ) : (
                <motion.div key="table" variants={fadeIn} initial="initial" animate="animate" exit="exit">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Title</TableHead>
                        <TableHead className="w-28">Severity</TableHead>
                        <TableHead className="w-32">Status</TableHead>
                        <TableHead className="w-24">Provider</TableHead>
                        <TableHead className="w-28">Created</TableHead>
                        <TableHead className="w-12" />
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {data.items.map((ticket, i) => {
                        const sevCfg = SEVERITY_CONFIG[ticket.severity_label];
                        const stCfg = STATUS_CONFIG[ticket.status];
                        return (
                          <motion.tr
                            key={ticket.id}
                            variants={tableRowVariants}
                            initial="initial"
                            animate="animate"
                            transition={{ ...ease, delay: i * 0.04 }}
                            className="group border-b border-border/60 transition-colors hover:bg-accent/30"
                          >
                            <TableCell className="max-w-sm py-3">
                              <div className="flex items-start gap-2">
                                <motion.div
                                  className={`mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full ${sevCfg?.dot ?? "bg-muted-foreground"}`}
                                  animate={ticket.severity_label === "critical" ? { scale: [1, 1.4, 1] } : {}}
                                  transition={{ duration: 1.5, repeat: Infinity }}
                                />
                                <span className="truncate text-sm font-medium">{ticket.title}</span>
                              </div>
                            </TableCell>
                            <TableCell className="py-3">
                              <Badge
                                variant="outline"
                                className={`text-xs ${sevCfg?.color ?? ""}`}
                              >
                                {sevCfg?.label ?? ticket.severity_label}
                              </Badge>
                            </TableCell>
                            <TableCell className="py-3">
                              <Badge
                                variant="outline"
                                className={`gap-1 text-xs ${stCfg?.color ?? ""}`}
                              >
                                {stCfg?.icon}
                                {stCfg?.label ?? ticket.status}
                              </Badge>
                            </TableCell>
                            <TableCell className="py-3 text-xs capitalize text-muted-foreground">
                              {ticket.provider}
                            </TableCell>
                            <TableCell className="py-3 text-xs text-muted-foreground">
                              {format(new Date(ticket.created_at), "MMM d, yyyy")}
                            </TableCell>
                            <TableCell className="py-3">
                              {ticket.external_url && (
                                <motion.a
                                  href={ticket.external_url}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="text-muted-foreground hover:text-foreground"
                                  whileHover={{ scale: 1.2 }}
                                  whileTap={{ scale: 0.9 }}
                                >
                                  <ExternalLink className="size-4" />
                                </motion.a>
                              )}
                            </TableCell>
                          </motion.tr>
                        );
                      })}
                    </TableBody>
                  </Table>
                </motion.div>
              )}
            </AnimatePresence>
          </CardContent>
        </Card>
      </motion.div>

      {/* Pagination */}
      {data && data.pages > 1 && (
        <motion.div
          variants={fadeIn}
          initial="initial"
          animate="animate"
          transition={{ ...ease, delay: 0.25 }}
          className="flex items-center justify-between"
        >
          <p className="text-xs text-muted-foreground">
            Page {data.page} of {data.pages}
          </p>
          <div className="flex gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={data.page <= 1}
              onClick={() => handlePageChange(data.page - 1)}
            >
              Previous
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={data.page >= data.pages}
              onClick={() => handlePageChange(data.page + 1)}
            >
              Next
            </Button>
          </div>
        </motion.div>
      )}

      <CreateTicketDialog open={dialogOpen} onOpenChange={setDialogOpen} />
    </motion.div>
  );
}
