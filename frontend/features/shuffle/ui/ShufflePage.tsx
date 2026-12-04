"use client";

import React from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Activity,
  AlertTriangle,
  BookOpen,
  Clock,
  ExternalLink,
  Network,
  Search,
  ShieldAlert,
  TrendingUp,
  Wifi,
  WifiOff,
  Workflow,
  Zap,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { fadeIn, slideInUp, pageTransition } from "@/lib/motion";
import { useShuffleEvents } from "../hooks";
import { ShuffleEventCard } from "./ShuffleEventCard";

type SeverityFilter = "all" | "critical" | "high" | "medium" | "low" | "other";

const ENRICHMENT_APIS = [
  {
    name: "AbuseIPDB",
    icon: <ShieldAlert className="h-4 w-4" />,
    purpose: "IP abuse confidence scoring and crowdsourced report history",
    hint: "Score attacker_ip / target_ip, auto-prioritise high-confidence abuse IPs",
    url: "https://docs.abuseipdb.com/",
    free: "Free plan — 1 000 checks/day",
    color: "text-red-400",
    bg: "border-red-500/20 bg-red-500/5",
  },
  {
    name: "Shodan InternetDB",
    icon: <Network className="h-4 w-4" />,
    purpose: "Open ports, banners, CPEs and exposed CVEs by IP — no key needed",
    hint: "Enrich each IP in ip_addresses[] inline on the event card",
    url: "https://internetdb.shodan.io/",
    free: "Free / no API key",
    color: "text-amber-400",
    bg: "border-amber-500/20 bg-amber-500/5",
  },
  {
    name: "FIRST EPSS",
    icon: <TrendingUp className="h-4 w-4" />,
    purpose:
      "Exploit Prediction Scoring System — per-CVE exploitation likelihood",
    hint: "Add EPSS probability badge next to CVE IDs in alert payloads",
    url: "https://api.first.org/data/v1/epss",
    free: "Public API",
    color: "text-sky-400",
    bg: "border-sky-500/20 bg-sky-500/5",
  },
  {
    name: "URLhaus",
    icon: <Zap className="h-4 w-4" />,
    purpose: "Malware URL and payload database by abuse.ch",
    hint: "Check request_url and malware_signature against known malware campaigns",
    url: "https://urlhaus-api.abuse.ch/",
    free: "Free with Auth-Key",
    color: "text-purple-400",
    bg: "border-purple-500/20 bg-purple-500/5",
  },
  {
    name: "VirusTotal",
    icon: <BookOpen className="h-4 w-4" />,
    purpose: "Multi-engine file / URL / hash scanning aggregator",
    hint: "Submit malware_signature (MD5/SHA-256) for a multi-AV verdict",
    url: "https://www.virustotal.com/api/v3/",
    free: "Free — 4 req/min",
    color: "text-blue-400",
    bg: "border-blue-500/20 bg-blue-500/5",
  },
  {
    name: "AlienVault OTX",
    icon: <Activity className="h-4 w-4" />,
    purpose: "Open Threat Exchange — pulses, IoCs and APT campaign context",
    hint: "Cross-reference IPs, hashes and domains against community IoCs",
    url: "https://otx.alienvault.com/api",
    free: "Free API key",
    color: "text-emerald-400",
    bg: "border-emerald-500/20 bg-emerald-500/5",
  },
];

function StatCard({
  icon,
  label,
  value,
  sub,
  accent,
  delay = 0,
}: {
  icon: React.ReactNode;
  label: string;
  value: string | number;
  sub: string;
  accent: string;
  delay?: number;
}) {
  return (
    <motion.div
      variants={slideInUp}
      initial="initial"
      animate="animate"
      transition={{ duration: 0.28, ease: [0.22, 1, 0.36, 1], delay }}
    >
      <Card className="overflow-hidden">
        <CardHeader className="pb-1 pt-4 px-4">
          <div className="flex items-center justify-between">
            <CardDescription className="text-xs">{label}</CardDescription>
            <span className={accent}>{icon}</span>
          </div>
          <CardTitle className={`text-2xl font-bold ${accent}`}>
            {value}
          </CardTitle>
        </CardHeader>
        <CardContent className="pb-4 pt-0 px-4">
          <p className="text-[11px] text-muted-foreground">{sub}</p>
        </CardContent>
      </Card>
    </motion.div>
  );
}

export function ShufflePage() {
  const { events, connected, error } = useShuffleEvents();
  const [query, setQuery] = React.useState("");
  const [severity, setSeverity] = React.useState<SeverityFilter>("all");

  const stats = React.useMemo(() => {
    const total = events.length;
    const critical = events.filter(
      (ev) => ev.payload?.alert?.severity?.toLowerCase() === "critical",
    ).length;
    const high = events.filter(
      (ev) => ev.payload?.alert?.severity?.toLowerCase() === "high",
    ).length;
    const latest = events[0]?.received_at ?? null;

    const byType: Record<string, number> = {};
    for (const ev of events) {
      const p = ev.payload;
      const t = p.alert
        ? "Threat Alert"
        : p.ip_addresses || p.malware_signature
          ? "Endpoint Scan"
          : p["$exec"]
            ? "Watcher Alert"
            : p["$disable_user_"]
              ? "IP Analysis"
              : p["$iris_v2_1"]
                ? "IRIS Case"
                : p["$shuffle_tools_1"]
                  ? "SSH Action"
                  : "Unknown";
      byType[t] = (byType[t] ?? 0) + 1;
    }

    return { total, critical, high, latest, byType };
  }, [events]);

  const filtered = React.useMemo(() => {
    const q = query.trim().toLowerCase();
    const known = new Set(["critical", "high", "medium", "low"]);
    return events.filter((ev) => {
      const level = (ev.payload?.alert?.severity ?? "").toLowerCase();
      if (severity !== "all") {
        if (severity === "other" ? known.has(level) : level !== severity)
          return false;
      }
      return !q || JSON.stringify(ev.payload).toLowerCase().includes(q);
    });
  }, [events, query, severity]);

  const latestLabel = stats.latest
    ? new Date(stats.latest).toLocaleString()
    : "—";

  return (
    <div className="space-y-6">
      {/* Hero */}
      <motion.div
        {...fadeIn}
        transition={pageTransition}
        className="rounded-xl border border-border/60 bg-linear-to-r from-cyan-500/10 via-sky-500/5 to-transparent p-4 md:p-5"
      >
        <div className="flex items-center justify-between gap-3 flex-wrap">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-cyan-500/20 bg-cyan-500/10">
              <Workflow className="h-5 w-5 text-cyan-500" />
            </div>
            <div>
              <h1 className="text-base font-semibold leading-tight">
                Shuffle SOAR Integration
              </h1>
              <p className="text-xs text-muted-foreground">
                Live workflow stream — triage, IOC tracking and response actions
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2 text-xs">
            <span
              className={`h-2 w-2 rounded-full animate-pulse ${
                connected ? "bg-emerald-500" : "bg-amber-500"
              }`}
            />
            {connected ? (
              <span className="font-medium text-emerald-500">Live stream</span>
            ) : (
              <span className="text-amber-500">Reconnecting…</span>
            )}
          </div>
        </div>
      </motion.div>

      {/* Stat cards */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          icon={<Workflow className="h-4 w-4" />}
          label="Total Events"
          value={stats.total}
          sub="Visible in current stream"
          accent="text-cyan-500"
          delay={0}
        />
        <StatCard
          icon={<ShieldAlert className="h-4 w-4" />}
          label="Critical / High"
          value={`${stats.critical} / ${stats.high}`}
          sub="Requires immediate attention"
          accent="text-red-500"
          delay={0.05}
        />
        <StatCard
          icon={
            connected ? (
              <Wifi className="h-4 w-4" />
            ) : (
              <WifiOff className="h-4 w-4" />
            )
          }
          label="Stream Health"
          value={connected ? "Live" : "Down"}
          sub="SSE endpoint status"
          accent={connected ? "text-emerald-500" : "text-amber-500"}
          delay={0.1}
        />
        <StatCard
          icon={<Clock className="h-4 w-4" />}
          label="Last Ingest"
          value={stats.total > 0 ? latestLabel.slice(0, 16) : "—"}
          sub="Most recent webhook event"
          accent="text-muted-foreground"
          delay={0.15}
        />
      </div>

      {/* Payload type distribution */}
      {stats.total > 0 && (
        <motion.div {...fadeIn} transition={{ ...pageTransition, delay: 0.2 }}>
          <Card>
            <CardHeader className="pb-2 pt-3 px-4">
              <CardTitle className="text-[10px] font-semibold uppercase tracking-widest text-muted-foreground">
                Payload Type Distribution
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 px-4 pb-3">
              {Object.entries(stats.byType)
                .sort((a, b) => b[1] - a[1])
                .map(([type, count]) => (
                  <div key={type} className="flex items-center gap-3">
                    <span className="w-28 shrink-0 text-[11px] text-muted-foreground">
                      {type}
                    </span>
                    <Progress
                      value={(count / stats.total) * 100}
                      className="h-1.5 flex-1"
                    />
                    <span className="w-6 text-right font-mono text-[11px] text-foreground">
                      {count}
                    </span>
                  </div>
                ))}
            </CardContent>
          </Card>
        </motion.div>
      )}

      {/* Error banner */}
      {error && (
        <div className="flex items-center gap-2 rounded-md border border-destructive/30 bg-destructive/10 px-4 py-2 text-xs text-destructive">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          {error}
        </div>
      )}

      {/* Tabs */}
      <Tabs defaultValue="events">
        <TabsList>
          <TabsTrigger value="events" className="gap-1.5 text-xs">
            <Activity className="h-3.5 w-3.5" />
            Events
            {stats.total > 0 && (
              <Badge
                variant="secondary"
                className="ml-1 h-4 px-1.5 text-[10px]"
              >
                {stats.total}
              </Badge>
            )}
          </TabsTrigger>
          <TabsTrigger value="enrichment" className="gap-1.5 text-xs">
            <Zap className="h-3.5 w-3.5" />
            Enrichment APIs
          </TabsTrigger>
        </TabsList>

        {/* ── Events tab ──────────────────────────────────── */}
        <TabsContent value="events" className="mt-4 space-y-4">
          {/* Filter bar */}
          <Card>
            <CardContent className="flex flex-col gap-3 px-4 py-3 sm:flex-row">
              <div className="relative flex-1">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                <input
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="Search IP, hash, rule_id, CVE, user…"
                  className="h-8 w-full rounded-md border border-input bg-background pl-9 pr-3 text-xs focus:outline-none focus:ring-2 focus:ring-ring/50"
                />
              </div>
              <Select
                value={severity}
                onValueChange={(v) => setSeverity(v as SeverityFilter)}
              >
                <SelectTrigger className="h-8 w-full text-xs sm:w-48">
                  <SelectValue placeholder="Severity" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All severity levels</SelectItem>
                  <SelectItem value="critical">Critical</SelectItem>
                  <SelectItem value="high">High</SelectItem>
                  <SelectItem value="medium">Medium</SelectItem>
                  <SelectItem value="low">Low</SelectItem>
                  <SelectItem value="other">Other / Unknown</SelectItem>
                </SelectContent>
              </Select>
            </CardContent>
          </Card>

          {/* Empty state */}
          {filtered.length === 0 && !error && (
            <motion.div
              {...fadeIn}
              transition={pageTransition}
              className="flex flex-col items-center justify-center gap-3 py-20 text-muted-foreground"
            >
              <ShieldAlert className="h-10 w-10 opacity-20" />
              <div className="text-center">
                <p className="text-sm">No events match your current filters.</p>
                <p className="mt-1 text-xs">
                  Waiting for data on{" "}
                  <span className="font-mono">
                    POST /api/v1/shuffle/metrics
                  </span>
                </p>
              </div>
            </motion.div>
          )}

          {/* Event list */}
          <div className="space-y-3">
            <AnimatePresence mode="popLayout">
              {filtered.map((ev, i) => (
                <ShuffleEventCard key={String(ev.id)} event={ev} index={i} />
              ))}
            </AnimatePresence>
          </div>
        </TabsContent>

        {/* ── Enrichment APIs tab ─────────────────────────── */}
        <TabsContent value="enrichment" className="mt-4">
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {ENRICHMENT_APIS.map((api, i) => (
              <motion.div
                key={api.name}
                variants={slideInUp}
                initial="initial"
                animate="animate"
                transition={{
                  duration: 0.25,
                  ease: [0.22, 1, 0.36, 1],
                  delay: i * 0.06,
                }}
              >
                <Card className={`h-full border ${api.bg}`}>
                  <CardHeader className="pb-2 pt-4 px-4">
                    <div className="flex items-center justify-between gap-2">
                      <div
                        className={`flex items-center gap-2 text-sm font-semibold ${api.color}`}
                      >
                        {api.icon}
                        {api.name}
                      </div>
                      <a
                        href={api.url}
                        target="_blank"
                        rel="noreferrer"
                        className="flex items-center gap-1 text-[11px] text-muted-foreground hover:text-foreground"
                      >
                        <ExternalLink className="h-3 w-3" />
                        Docs
                      </a>
                    </div>
                    <p className="mt-1 text-xs text-muted-foreground">
                      {api.purpose}
                    </p>
                  </CardHeader>
                  <CardContent className="space-y-2 px-4 pb-4">
                    <div className="rounded-md border border-border/50 bg-background/60 px-2.5 py-1.5 text-[11px]">
                      <span className="font-medium">Integration hint: </span>
                      <span className="text-muted-foreground">{api.hint}</span>
                    </div>
                    <span className="text-[11px] text-muted-foreground">
                      {api.free}
                    </span>
                  </CardContent>
                </Card>
              </motion.div>
            ))}
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}
