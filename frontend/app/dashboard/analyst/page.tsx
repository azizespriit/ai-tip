"use client";

import * as React from "react";
import Link from "next/link";
import { motion, AnimatePresence } from "motion/react";
import {
  AlertTriangle,
  FileText,
  Loader2,
  ShieldAlert,
  Target,
  Ticket,
  TrendingUp,
  Search,
  Bug,
} from "lucide-react";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { useDashboardStats, useDashboardDistribution } from "@/features/dashboard/hooks";
import { ThreatSummaryModule } from "@/features/dashboard/ui/ThreatSummaryModule";
import {
  pageVariants,
  pageTransition,
  cardVariants,
  staggerContainer,
  staggerContainerFast,
  fadeIn,
  slideInLeft,
  slideInRight,
  ease,
  easeSlow,
} from "@/lib/motion";

// ── Severity config ───────────────────────────────────────────────────────

const SEVERITY_CONFIG = [
  { key: "critical", label: "Critical", color: "text-red-400", bg: "bg-red-500/8 border-red-500/20", bar: "bg-red-500" },
  { key: "high",     label: "High",     color: "text-orange-400", bg: "bg-orange-500/8 border-orange-500/20", bar: "bg-orange-500" },
  { key: "medium",   label: "Medium",   color: "text-yellow-400", bg: "bg-amber-500/8 border-amber-500/20",   bar: "bg-yellow-500" },
  { key: "low",      label: "Low",      color: "text-emerald-400", bg: "bg-emerald-500/8 border-emerald-500/20", bar: "bg-emerald-500" },
] as const;

const QUICK_LINKS = [
  {
    href: "/dashboard/threats",
    icon: ShieldAlert,
    iconColor: "text-red-400",
    iconBg: "bg-red-500/10",
    title: "Threat Radar",
    description: "Browse CTI articles, severity scores, and ATT&CK enrichments.",
  },
  {
    href: "/dashboard/iocs",
    icon: Search,
    iconColor: "text-blue-400",
    iconBg: "bg-blue-500/10",
    title: "IOC Explorer",
    description: "Search, filter and whitelist extracted indicators of compromise.",
  },
  {
    href: "/dashboard/tickets",
    icon: Ticket,
    iconColor: "text-indigo-400",
    iconBg: "bg-indigo-500/10",
    title: "Tickets",
    description: "View and manage incident-response tickets and remediation tasks.",
  },
  {
    href: "/dashboard/chatbot",
    icon: Bug,
    iconColor: "text-purple-400",
    iconBg: "bg-purple-500/10",
    title: "AI Assistant",
    description: "Ask questions about threats, CVEs, and security recommendations.",
  },
  {
    href: "/dashboard/scoring",
    icon: TrendingUp,
    iconColor: "text-emerald-400",
    iconBg: "bg-emerald-500/10",
    title: "Scoring",
    description: "Review architecture-aware threat scores and risk breakdowns.",
  },
  {
    href: "/dashboard/remediations",
    icon: Target,
    iconColor: "text-yellow-400",
    iconBg: "bg-yellow-500/10",
    title: "Remediations",
    description: "View AI-generated remediation guidance for scored threats.",
  },
];

// ── Page ──────────────────────────────────────────────────────────────────

export default function AnalystDashboardPage() {
  const { data: stats, isLoading, isError } = useDashboardStats();
  const { data: distribution } = useDashboardDistribution();

  const totalScored = distribution
    ? (distribution.critical + distribution.high + distribution.medium + distribution.low)
    : 0;

  return (
    <motion.div
      variants={pageVariants}
      initial="initial"
      animate="animate"
      exit="exit"
      transition={pageTransition}
      className="mx-auto flex w-full max-w-300 flex-col gap-6"
    >
      {/* ── Header ──────────────────────────────────────────── */}
      <motion.div
        variants={slideInLeft}
        initial="initial"
        animate="animate"
        transition={easeSlow}
      >
        <h1 className="text-2xl font-bold tracking-tight">Analyst Workspace</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Real-time threat intelligence, indicators, and incident management.
        </p>
      </motion.div>

      {/* ── Stat Cards ──────────────────────────────────────── */}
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
          >
            <Card>
              <CardContent className="flex items-center gap-2 p-6 text-sm text-muted-foreground">
                <AlertTriangle className="size-4 text-destructive" />
                Dashboard stats unavailable — backend endpoint may still be initialising.
              </CardContent>
            </Card>
          </motion.div>
        ) : stats ? (
          <motion.div
            key="stats"
            variants={staggerContainer}
            initial="initial"
            animate="animate"
            className="grid gap-4 sm:grid-cols-2 md:grid-cols-4"
          >
            {[
              {
                icon: <FileText className="size-5 text-blue-400" />,
                iconBg: "bg-blue-500/10",
                label: "Total Articles",
                value: stats.total_articles,
                sub: `+${stats.articles_last_24h} today`,
                href: "/dashboard/threats",
              },
              {
                icon: <ShieldAlert className="size-5 text-red-400" />,
                iconBg: "bg-red-500/10",
                label: "Critical Threats",
                value: stats.critical_threats,
                sub: `${stats.high_threats} high severity`,
                href: "/dashboard/threats",
              },
              {
                icon: <Target className="size-5 text-purple-400" />,
                iconBg: "bg-purple-500/10",
                label: "Total IOCs",
                value: stats.total_iocs,
                href: "/dashboard/iocs",
              },
              {
                icon: <Ticket className="size-5 text-indigo-400" />,
                iconBg: "bg-indigo-500/10",
                label: "Open Tickets",
                value: stats.total_tickets,
                href: "/dashboard/tickets",
              },
            ].map((card) => (
              <AnimatedStatCard key={card.label} {...card} />
            ))}
          </motion.div>
        ) : null}
      </AnimatePresence>

      {/* ── Summary Module (live feed + pipeline) ───────────── */}
      <motion.div
        variants={fadeIn}
        initial="initial"
        animate="animate"
        transition={{ ...ease, delay: 0.15 }}
      >
        <ThreatSummaryModule />
      </motion.div>

      {/* ── Severity Distribution ────────────────────────────── */}
      {distribution && totalScored > 0 && (
        <motion.div
          variants={slideInRight}
          initial="initial"
          animate="animate"
          transition={{ ...easeSlow, delay: 0.2 }}
        >
          <Card className="border-border/60 bg-card/80 backdrop-blur-sm">
            <CardHeader className="border-b border-border/60 pb-3">
              <CardTitle className="text-sm font-semibold">Severity Distribution</CardTitle>
              <CardDescription>
                {totalScored} scored threats across all severity levels.
              </CardDescription>
            </CardHeader>
            <CardContent className="pt-4">
              <motion.div
                variants={staggerContainerFast}
                initial="initial"
                animate="animate"
                className="grid gap-3 sm:grid-cols-2 md:grid-cols-4"
              >
                {SEVERITY_CONFIG.map((s, i) => {
                  const count = distribution[s.key];
                  const pct = totalScored > 0 ? Math.round((count / totalScored) * 100) : 0;
                  return (
                    <motion.div
                      key={s.key}
                      variants={cardVariants}
                      whileHover="hover"
                      transition={{ ...ease, delay: i * 0.06 }}
                      className={`rounded-xl border p-3 ${s.bg} cursor-default`}
                    >
                      <motion.p
                        className={`text-2xl font-bold tabular-nums ${s.color}`}
                        initial={{ opacity: 0, scale: 0.5 }}
                        animate={{ opacity: 1, scale: 1 }}
                        transition={{ type: "spring", stiffness: 400, damping: 20, delay: 0.25 + i * 0.07 }}
                      >
                        {count}
                      </motion.p>
                      <p className="mt-0.5 text-xs font-medium text-muted-foreground">{s.label}</p>
                      {/* mini progress bar */}
                      <div className="mt-2 h-1 w-full overflow-hidden rounded-full bg-black/10 dark:bg-white/10">
                        <motion.div
                          className={`h-full rounded-full ${s.bar}`}
                          initial={{ width: 0 }}
                          animate={{ width: `${pct}%` }}
                          transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1], delay: 0.3 + i * 0.07 }}
                        />
                      </div>
                      <p className="mt-1 text-[10px] text-muted-foreground">{pct}% of total</p>
                    </motion.div>
                  );
                })}
              </motion.div>
            </CardContent>
          </Card>
        </motion.div>
      )}

      {/* ── Quick Links ──────────────────────────────────────── */}
      <motion.div
        variants={staggerContainer}
        initial="initial"
        animate="animate"
        className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3"
      >
        {QUICK_LINKS.map((link, i) => (
          <QuickLinkCard key={link.href} {...link} index={i} />
        ))}
      </motion.div>
    </motion.div>
  );
}

// ── Sub-components ────────────────────────────────────────────────────────

function AnimatedStatCard({
  icon,
  iconBg,
  label,
  value,
  sub,
  href,
}: {
  icon: React.ReactNode;
  iconBg: string;
  label: string;
  value: number;
  sub?: string;
  href?: string;
}) {
  const inner = (
    <motion.div variants={cardVariants} whileHover="hover">
      <Card className="border-border/60 bg-card/80 backdrop-blur-sm transition-colors hover:border-foreground/20">
        <CardContent className="flex items-center gap-3 p-4">
          <div className={`rounded-lg p-2 ${iconBg}`}>{icon}</div>
          <div>
            <motion.p
              className="text-2xl font-bold tabular-nums"
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ type: "spring", stiffness: 300, damping: 20, delay: 0.2 }}
            >
              {value.toLocaleString()}
            </motion.p>
            <p className="text-xs text-muted-foreground">{label}</p>
            {sub && <p className="text-[11px] text-muted-foreground/60">{sub}</p>}
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
  return href ? <Link href={href}>{inner}</Link> : inner;
}

function QuickLinkCard({
  href,
  icon: Icon,
  iconColor,
  iconBg,
  title,
  description,
  index,
}: {
  href: string;
  icon: React.ElementType;
  iconColor: string;
  iconBg: string;
  title: string;
  description: string;
  index: number;
}) {
  return (
    <motion.div
      variants={cardVariants}
      whileHover="hover"
      transition={{ ...ease, delay: index * 0.05 }}
    >
      <Link href={href} className="block h-full">
        <Card className="h-full border-border/60 bg-card/80 backdrop-blur-sm transition-all hover:border-primary/30 hover:shadow-md hover:shadow-primary/5">
          <CardHeader className="pb-2">
            <div className="flex items-center gap-2">
              <motion.div
                className={`rounded-lg p-1.5 ${iconBg}`}
                whileHover={{ rotate: [0, -10, 10, 0] }}
                transition={{ duration: 0.4 }}
              >
                <Icon className={`h-4 w-4 ${iconColor}`} />
              </motion.div>
              <CardTitle className="text-sm font-semibold">{title}</CardTitle>
            </div>
          </CardHeader>
          <CardContent>
            <p className="text-xs text-muted-foreground leading-relaxed">{description}</p>
          </CardContent>
        </Card>
      </Link>
    </motion.div>
  );
}
