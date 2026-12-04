"use client";

import * as React from "react";
import Link from "next/link";
import { format } from "date-fns";
import { motion, AnimatePresence } from "motion/react";
import {
  pageVariants,
  pageTransition,
  cardVariants,
  staggerContainer,
  staggerContainerFast,
  badgeVariants,
  tabContentVariants,
  fadeIn,
  slideInLeft,
  slideInUp,
  ease,
  easeSlow,
} from "@/lib/motion";
import {
  AlertTriangle,
  ArrowLeft,
  Bug,
  Copy,
  Edit,
  ExternalLink,
  FileText,
  Loader2,
  RefreshCw,
  Save,
  Settings2,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Tag,
  Target,
  X,
} from "lucide-react";
import Markdown from "react-markdown";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Alert,
  AlertDescription,
  AlertTitle,
} from "@/components/ui/alert";
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Textarea } from "@/components/ui/textarea";
import { Slider } from "@/components/ui/slider";
import { Label } from "@/components/ui/label";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";

import {
  useArticleDetail,
  useArticleSummary,
  useGenerateArticleSummary,
  useGenerateRemediation,
  useRegenerateRemediation,
  useRefreshScoreDetail,
  useRemediation,
  useScoreDetail,
  useScoreExplanation,
  useUpdateRemediation,
} from "../hooks";
import type {
  ScoreBreakdown,
  ScoreDimensionBreakdown,
  SeverityLabel,
} from "../types";
import { useAuthStore } from "@/features/auth/store";

// ── Severity config ──────────────────────────────────────────

const SEVERITY_CONFIG: Record<
  SeverityLabel,
  { color: string; icon: React.ElementType; bg: string; bar: string }
> = {
  critical: {
    color: "text-red-500",
    icon: ShieldAlert,
    bg: "bg-red-500/10 border-red-500/30",
    bar: "bg-red-500",
  },
  high: {
    color: "text-orange-500",
    icon: AlertTriangle,
    bg: "bg-orange-500/10 border-orange-500/30",
    bar: "bg-orange-500",
  },
  medium: {
    color: "text-yellow-500",
    icon: AlertTriangle,
    bg: "bg-yellow-500/10 border-yellow-500/30",
    bar: "bg-yellow-500",
  },
  low: {
    color: "text-emerald-500",
    icon: ShieldCheck,
    bg: "bg-emerald-500/10 border-emerald-500/30",
    bar: "bg-emerald-500",
  },
};

function ScoreGauge({
  label,
  value,
  color,
}: {
  label: string;
  value: number;
  color: string;
}) {
  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex items-center justify-between">
        <span className="text-xs text-muted-foreground">{label}</span>
        <motion.span
          className={`text-sm font-bold tabular-nums ${color}`}
          initial={{ opacity: 0, scale: 0.5 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{
            type: "spring",
            stiffness: 400,
            damping: 20,
            delay: 0.3,
          }}
        >
          {value.toFixed(1)}
        </motion.span>
      </div>
      <div className="h-2 w-full overflow-hidden rounded-full bg-muted">
        <motion.div
          className={`h-full rounded-full ${color.replace("text-", "bg-")}`}
          initial={{ width: 0 }}
          animate={{ width: `${Math.min(value, 100)}%` }}
          transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1], delay: 0.2 }}
        />
      </div>
    </div>
  );
}

// ── Copyable IOC value ───────────────────────────────────────

function CopyableValue({ value }: { value: string }) {
  const copy = () => {
    navigator.clipboard.writeText(value);
    toast.success("Copied to clipboard");
  };
  return (
    <button
      onClick={copy}
      className="group/copy inline-flex max-w-xs items-center gap-1 font-mono text-xs"
    >
      <span className="truncate">{value}</span>
      <Copy className="hidden size-3 shrink-0 text-muted-foreground group-hover/copy:inline" />
    </button>
  );
}

function formatDateSafe(
  value: string | null | undefined,
  pattern: string,
): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return format(date, pattern);
}

function formatBreakdownName(name: string): string {
  return name
    .split("_")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

function BreakdownDimensionSection({
  title,
  dimension,
  toneClass,
}: {
  title: string;
  dimension: ScoreDimensionBreakdown | undefined;
  toneClass: string;
}) {
  if (!dimension) {
    return (
      <Card className="border border-border shadow-sm">
        <CardHeader className="pb-2">
          <CardTitle className="text-sm">{title}</CardTitle>
          <CardDescription>Component details unavailable.</CardDescription>
        </CardHeader>
      </Card>
    );
  }

  return (
    <Card className="border border-border shadow-sm">
      <CardHeader className="pb-2">
        <div className="flex items-center justify-between gap-2">
          <CardTitle className="text-sm">{title}</CardTitle>
          <Badge variant="outline" className={`text-[10px] ${toneClass}`}>
            {dimension.normalized.toFixed(1)} / 100
          </Badge>
        </div>
        <CardDescription>
          Raw {dimension.raw_total.toFixed(1)} / {dimension.available_max.toFixed(1)}
        </CardDescription>
      </CardHeader>
      <CardContent className="pt-0">
        <Accordion type="multiple" className="w-full">
          {Object.entries(dimension.components).map(([name, component]) => (
            <AccordionItem key={name} value={`${title}-${name}`}>
              <AccordionTrigger className="py-2 text-xs">
                <div className="flex w-full items-center justify-between gap-2 pr-2">
                  <span className="text-left">{formatBreakdownName(name)}</span>
                  <span className="font-mono text-[11px] text-muted-foreground">
                    {component.points.toFixed(1)} / {component.max_points.toFixed(1)}
                  </span>
                </div>
              </AccordionTrigger>
              <AccordionContent>
                <p className="text-[11px] text-muted-foreground">{component.reason}</p>
                {!component.available && (
                  <Badge variant="outline" className="mt-2 text-[10px]">
                    Unavailable
                  </Badge>
                )}
              </AccordionContent>
            </AccordionItem>
          ))}
        </Accordion>
      </CardContent>
    </Card>
  );
}
// ── ThreatDetailPage ─────────────────────────────────────────

export function ThreatDetailPage({ articleId }: { articleId: string }) {
  const article = useArticleDetail(articleId);
  const score = useScoreDetail(articleId);
  const scoreExplanation = useScoreExplanation(articleId);
  const refreshScore = useRefreshScoreDetail(articleId);
  const summary = useArticleSummary(articleId);
  const generateSummary = useGenerateArticleSummary(articleId);
  const remediation = useRemediation(articleId);
  const generateRemediation = useGenerateRemediation(articleId);
  const regenerateRemediation = useRegenerateRemediation(articleId);
  const updateRemediation = useUpdateRemediation(articleId);
  const currentUserRole = useAuthStore((state) => state.user?.role);
  const canManageGuidance =
    currentUserRole === "admin" || currentUserRole === "analyst";

  const [isEditingRemediation, setIsEditingRemediation] = React.useState(false);
  const [remediationDraft, setRemediationDraft] = React.useState("");
  const [showRegenOptions, setShowRegenOptions] = React.useState(false);
  const [regenMaxTokens, setRegenMaxTokens] = React.useState(1000);
  const [regenTemperature, setRegenTemperature] = React.useState(0.45);

  React.useEffect(() => {
    if (remediation.data?.content && !isEditingRemediation) {
      setRemediationDraft(remediation.data.content);
    }
  }, [isEditingRemediation, remediation.data?.content]);

  const onGenerateRemediation = async () => {
    if (!canManageGuidance) return;
    try {
      await generateRemediation.mutateAsync();
      toast.success("Remediation generated");
    } catch {
      toast.error("Failed to generate remediation");
    }
  };

  const onRegenerateRemediation = async () => {
    if (!canManageGuidance) return;
    try {
      await regenerateRemediation.mutateAsync({
        max_tokens: regenMaxTokens,
        temperature: regenTemperature,
      });
      setShowRegenOptions(false);
      toast.success("Remediation regenerated");
    } catch {
      toast.error("Failed to regenerate remediation");
    }
  };

  const onGenerateSummary = async (force: boolean = true) => {
    if (!canManageGuidance) return;
    try {
      await generateSummary.mutateAsync({ force });
      toast.success("Summary generation queued");
    } catch {
      toast.error("Failed to queue summary generation");
    }
  };

  const onRefreshScore = async () => {
    try {
      await refreshScore.mutateAsync();
      toast.success("Threat score recomputed");
    } catch {
      toast.error("Failed to refresh threat score");
    }
  };

  const onSaveRemediation = async () => {
    if (!canManageGuidance) return;
    try {
      await updateRemediation.mutateAsync({ content: remediationDraft });
      setIsEditingRemediation(false);
      toast.success("Remediation updated");
    } catch {
      toast.error("Failed to update remediation");
    }
  };

  if (article.isLoading) {
    return (
      <motion.div
        variants={fadeIn}
        initial="initial"
        animate="animate"
        className="flex flex-col gap-6"
      >
        <Skeleton className="h-8 w-48" />
        <Skeleton className="h-48 w-full" />
        <Skeleton className="h-96 w-full" />
      </motion.div>
    );
  }

  if (article.isError || !article.data) {
    return (
      <motion.div
        variants={slideInUp}
        initial="initial"
        animate="animate"
        className="flex flex-col items-center gap-4 py-20 text-center"
      >
        <AlertTriangle className="size-10 text-destructive" />
        <h2 className="text-lg font-semibold">Article Not Found</h2>
        <p className="text-sm text-muted-foreground">
          The article could not be loaded. It may not exist or the backend is
          unavailable.
        </p>
        <Button asChild variant="ghost" size="sm">
          <Link href="/dashboard/threats">
            <ArrowLeft className="mr-2 size-4" />
            Back to Threat Radar
          </Link>
        </Button>
      </motion.div>
    );
  }

  const a = article.data;
  const s = score.data;
  const explanationPayload = scoreExplanation.data;
  const iocs = a.iocs ?? [];
  const cves = a.cves ?? [];
  const tags = a.tags ?? [];
  const attackTechniques = a.attack_techniques ?? [];
  const threatEntities = a.threat_entities ?? [];
  const severity: SeverityLabel = s?.score.severity_label ?? "low";
  const cfg = SEVERITY_CONFIG[severity];
  const scoringBreakdown =
    (explanationPayload?.score_breakdown ??
      (s?.score.score_breakdown as ScoreBreakdown | undefined)) ??
    null;
  const relevanceBreakdown = scoringBreakdown?.relevance;
  const riskBreakdown = scoringBreakdown?.risk;
  const ticketCandidate = scoringBreakdown?.ticket_candidate;

  return (
    <motion.div
      variants={pageVariants}
      initial="initial"
      animate="animate"
      exit="exit"
      transition={pageTransition}
      className="flex flex-col gap-6"
    >
      {/* Back nav + title */}
      <motion.div
        variants={slideInLeft}
        initial="initial"
        animate="animate"
        transition={easeSlow}
        className="flex items-start gap-3"
      >
        <Button asChild variant="ghost" size="icon-sm" className="mt-1">
          <Link href="/dashboard/threats">
            <ArrowLeft className="size-4" />
          </Link>
        </Button>
        <div className="min-w-0 flex-1">
          <h1 className="text-xl font-bold leading-tight tracking-tight">
            {a.title}
          </h1>
          <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
            <Badge variant="secondary" className="text-xs">
              {a.status}
            </Badge>
            {a.published_at && (
              <span>
                Published {formatDateSafe(a.published_at, "MMM d, yyyy")}
              </span>
            )}
            {a.word_count && (
              <span>• {a.word_count.toLocaleString()} words</span>
            )}
            {a.language && <span>• {a.language.toUpperCase()}</span>}
            {a.url && (
              <a
                href={a.url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 hover:text-foreground"
              >
                Source <ExternalLink className="size-3" />
              </a>
            )}
          </div>
        </div>
      </motion.div>

      {/* Score Overview */}
      <AnimatePresence mode="wait">
        {s ? (
          <div className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="text-xs text-muted-foreground">
                Computed{" "}
                {formatDateSafe(
                  explanationPayload?.computed_at ?? s.score.computed_at,
                  "MMM d, yyyy HH:mm",
                )}
              </div>
              <Button
                size="sm"
                variant="outline"
                onClick={onRefreshScore}
                disabled={refreshScore.isPending}
              >
                {refreshScore.isPending ? (
                  <Loader2 className="mr-2 size-4 animate-spin" />
                ) : (
                  <RefreshCw className="mr-2 size-4" />
                )}
                Recompute Score
              </Button>
            </div>

            {ticketCandidate?.should_create && (
              <Alert className="border-orange-500/30 bg-orange-500/10">
                <ShieldAlert className="size-4 text-orange-400" />
                <AlertTitle className="text-sm">Ticket Candidate</AlertTitle>
                <AlertDescription className="text-xs text-orange-200/90">
                  This threat is marked {ticketCandidate.severity.toUpperCase()}
                  {ticketCandidate.sla_hours
                    ? ` with target SLA ${ticketCandidate.sla_hours}h`
                    : ""}{" "}
                  based on deterministic scoring.
                </AlertDescription>
              </Alert>
            )}

            <motion.div
              key="scores"
              variants={staggerContainer}
              initial="initial"
              animate="animate"
              className="grid gap-4 md:grid-cols-3"
            >
              {/* Severity Card */}
              <motion.div
                variants={cardVariants}
                whileHover="hover"
                transition={{ ...ease, delay: 0 }}
              >
                <Card className={`border ${cfg.bg} shadow-sm`}>
                  <CardContent className="flex flex-col items-center gap-2 p-6">
                    <motion.div
                      initial={{ scale: 0, rotate: -20 }}
                      animate={{ scale: 1, rotate: 0 }}
                      transition={{
                        type: "spring",
                        stiffness: 300,
                        damping: 20,
                        delay: 0.15,
                      }}
                    >
                      <cfg.icon className={`size-10 ${cfg.color}`} />
                    </motion.div>
                    <motion.p
                      className={`text-lg font-bold uppercase ${cfg.color}`}
                      initial={{ opacity: 0, y: 8 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: 0.25 }}
                    >
                      {severity}
                    </motion.p>
                    <p className="text-xs text-muted-foreground">
                      Severity Level
                    </p>
                  </CardContent>
                </Card>
              </motion.div>

              {/* Relevance */}
              <motion.div
                variants={cardVariants}
                whileHover="hover"
                transition={{ ...ease, delay: 0.07 }}
              >
                <Card className="border border-border shadow-sm">
                  <CardHeader className="pb-2">
                    <CardTitle className="text-sm">Relevance Score</CardTitle>
                    <CardDescription>Architecture match strength</CardDescription>
                  </CardHeader>
                  <CardContent>
                    <ScoreGauge
                      label="Relevance"
                      value={s.score.relevance_score}
                      color="text-blue-500"
                    />
                  </CardContent>
                </Card>
              </motion.div>

              {/* Risk */}
              <motion.div
                variants={cardVariants}
                whileHover="hover"
                transition={{ ...ease, delay: 0.14 }}
              >
                <Card className="border border-border shadow-sm">
                  <CardHeader className="pb-2">
                    <CardTitle className="text-sm">Risk Score</CardTitle>
                    <CardDescription>Intrinsic threat danger</CardDescription>
                  </CardHeader>
                  <CardContent>
                    <ScoreGauge
                      label="Risk"
                      value={s.score.risk_score}
                      color="text-rose-500"
                    />
                  </CardContent>
                </Card>
              </motion.div>
            </motion.div>
          </div>
        ) : score.isLoading ? (
          <motion.div
            key="score-skeleton"
            variants={fadeIn}
            initial="initial"
            animate="animate"
            exit="exit"
            className="grid gap-4 md:grid-cols-3"
          >
            {[0, 1, 2].map((i) => (
              <Skeleton key={i} className="h-32" />
            ))}
          </motion.div>
        ) : null}
      </AnimatePresence>

      {/* Tabs: Enrichments, IOCs, CVEs, Matches, Remediation */}
      <Tabs defaultValue="enrichments" className="w-full">
        <TabsList>
          <TabsTrigger value="enrichments" className="gap-1.5">
            <Tag className="size-3.5" />
            Enrichments
          </TabsTrigger>
          <TabsTrigger value="summary" className="gap-1.5">
            <FileText className="size-3.5" />
            Summary
          </TabsTrigger>
          <TabsTrigger value="article" className="gap-1.5">
            <FileText className="size-3.5" />
            Article
          </TabsTrigger>
          <TabsTrigger value="iocs" className="gap-1.5">
            <Target className="size-3.5" />
            IOCs ({iocs.length})
          </TabsTrigger>
          <TabsTrigger value="cves" className="gap-1.5">
            <Bug className="size-3.5" />
            CVEs ({cves.length})
          </TabsTrigger>
          {s && (
            <TabsTrigger value="matches" className="gap-1.5">
              <Shield className="size-3.5" />
              Matches ({s.matches.length})
            </TabsTrigger>
          )}
          <TabsTrigger value="remediation" className="gap-1.5">
            <FileText className="size-3.5" />
            Remediation
          </TabsTrigger>
        </TabsList>

        {/* Enrichments */}
        <TabsContent value="enrichments" className="mt-4">
          <motion.div
            variants={tabContentVariants}
            initial="initial"
            animate="animate"
            exit="exit"
            transition={ease}
            className="grid gap-4 md:grid-cols-2"
          >
            {/* Tags */}
            <Card className="border border-border shadow-sm">
              <CardHeader className="border-b border-border/70 pb-2">
                <CardTitle className="text-sm">Classification Tags</CardTitle>
              </CardHeader>
              <CardContent className="pt-3">
                {tags.length === 0 ? (
                  <p className="text-xs text-muted-foreground">
                    No classification tags extracted.
                  </p>
                ) : (
                  <motion.div
                    variants={staggerContainerFast}
                    initial="initial"
                    animate="animate"
                    className="flex flex-wrap gap-2"
                  >
                    {tags.map((t) => (
                      <motion.div key={t.label} variants={badgeVariants}>
                        <Tooltip>
                          <TooltipTrigger asChild>
                            <Badge variant="outline" className="text-xs gap-1">
                              <Tag className="size-3" />
                              {t.label}
                              <span className="text-muted-foreground">
                                {(t.score * 100).toFixed(0)}%
                              </span>
                            </Badge>
                          </TooltipTrigger>
                          <TooltipContent>
                            <p className="text-xs">{t.classification_model}</p>
                          </TooltipContent>
                        </Tooltip>
                      </motion.div>
                    ))}
                  </motion.div>
                )}
              </CardContent>
            </Card>

            {/* ATT&CK Techniques */}
            <Card className="border border-border shadow-sm">
              <CardHeader className="border-b border-border/70 pb-2">
                <CardTitle className="text-sm">ATT&CK Techniques</CardTitle>
              </CardHeader>
              <CardContent className="pt-3">
                {attackTechniques.length === 0 ? (
                  <p className="text-xs text-muted-foreground">
                    No techniques mapped.
                  </p>
                ) : (
                  <motion.div
                    variants={staggerContainerFast}
                    initial="initial"
                    animate="animate"
                    className="flex flex-wrap gap-2"
                  >
                    {attackTechniques.map((t) => (
                      <motion.div key={t.technique_id} variants={badgeVariants}>
                        <Badge variant="outline" className="font-mono text-xs">
                          {t.technique_id}
                          {t.technique_name && ` — ${t.technique_name}`}
                        </Badge>
                      </motion.div>
                    ))}
                  </motion.div>
                )}
              </CardContent>
            </Card>

            {/* Entities */}
            <Card className="border border-border shadow-sm md:col-span-2">
              <CardHeader className="border-b border-border/70 pb-2">
                <CardTitle className="text-sm">Threat Entities</CardTitle>
              </CardHeader>
              <CardContent className="p-0">
                {threatEntities.length === 0 ? (
                  <div className="flex flex-col items-center gap-2 p-8 text-center text-muted-foreground">
                    <Shield className="size-8" />
                    <p className="text-sm">
                      No threat entities extracted from this article.
                    </p>
                  </div>
                ) : (
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Type</TableHead>
                        <TableHead>Value</TableHead>
                        <TableHead>Confidence</TableHead>
                        <TableHead>Model</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {threatEntities.map((ent) => (
                        <TableRow key={ent.id}>
                          <TableCell>
                            <Badge variant="secondary" className="text-xs">
                              {ent.entity_type}
                            </Badge>
                          </TableCell>
                          <TableCell className="font-mono text-xs">
                            {ent.value}
                          </TableCell>
                          <TableCell className="text-xs">
                            {(ent.confidence * 100).toFixed(0)}%
                          </TableCell>
                          <TableCell className="text-xs text-muted-foreground">
                            {ent.extraction_model}
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                )}
              </CardContent>
            </Card>
          </motion.div>
        </TabsContent>

        {/* Summary */}
        <TabsContent value="summary" className="mt-4">
          <motion.div
            variants={tabContentVariants}
            initial="initial"
            animate="animate"
            transition={ease}
          >
            <Card className="border border-border shadow-sm">
              <CardHeader className="border-b border-border/70">
                <div className="flex items-center justify-between gap-2">
                  <div>
                    <CardTitle className="text-sm">AI Threat Summary</CardTitle>
                    <CardDescription>
                      Concise synthesis generated from article content, IOCs,
                      CVEs, and ATT&CK techniques.
                    </CardDescription>
                  </div>
                  {canManageGuidance ? (
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => onGenerateSummary(true)}
                      disabled={generateSummary.isPending}
                    >
                      {generateSummary.isPending ? (
                        <Loader2 className="mr-2 size-4 animate-spin" />
                      ) : (
                        <RefreshCw className="mr-2 size-4" />
                      )}
                      Regenerate
                    </Button>
                  ) : (
                    <Badge variant="outline" className="text-[11px]">
                      Read-only
                    </Badge>
                  )}
                </div>
              </CardHeader>
              <CardContent className="pt-4">
                {summary.isLoading ? (
                  <div className="flex items-center gap-2 text-sm text-muted-foreground">
                    <Loader2 className="size-4 animate-spin" />
                    Loading summary...
                  </div>
                ) : summary.isError || !summary.data ? (
                  <div className="flex flex-col items-center gap-3 py-8 text-center">
                    <FileText className="size-8 text-muted-foreground" />
                    <p className="text-sm text-muted-foreground">
                      No AI summary available yet.
                    </p>
                    {canManageGuidance ? (
                      <Button
                        size="sm"
                        onClick={() => onGenerateSummary(true)}
                        disabled={generateSummary.isPending}
                      >
                        {generateSummary.isPending ? (
                          <Loader2 className="mr-2 size-4 animate-spin" />
                        ) : (
                          <RefreshCw className="mr-2 size-4" />
                        )}
                        Generate Summary
                      </Button>
                    ) : (
                      <p className="text-xs text-muted-foreground">
                        Ask an analyst or admin to generate this summary.
                      </p>
                    )}
                  </div>
                ) : (
                  <div className="space-y-3">
                    <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                      <Badge variant="secondary">
                        {summary.data.model_name ?? "unknown model"}
                      </Badge>
                      {summary.data.generated_at && (
                        <span>
                          Generated{" "}
                          {formatDateSafe(
                            summary.data.generated_at,
                            "MMM d, yyyy HH:mm",
                          )}
                        </span>
                      )}
                    </div>
                    <div className="prose prose-sm prose-invert max-w-none">
                      <pre className="whitespace-pre-wrap text-xs leading-relaxed text-foreground/90">
                        {summary.data.summary}
                      </pre>
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          </motion.div>
        </TabsContent>

        {/* Article */}
        <TabsContent value="article" className="mt-4">
          <motion.div
            variants={tabContentVariants}
            initial="initial"
            animate="animate"
            transition={ease}
          >
            <Card className="border border-border shadow-sm">
              <CardHeader className="border-b border-border/70">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <CardTitle className="text-sm">Article Content</CardTitle>
                    <CardDescription>
                      Read the ingested article body used by enrichment and
                      scoring.
                    </CardDescription>
                  </div>
                  {a.url && (
                    <Button asChild size="sm" variant="outline">
                      <a href={a.url} target="_blank" rel="noopener noreferrer">
                        View Source
                        <ExternalLink className="ml-2 size-4" />
                      </a>
                    </Button>
                  )}
                </div>
              </CardHeader>
              <CardContent className="pt-4">
                {a.cleaned_content ? (
                  <div className="prose prose-sm prose-invert max-w-none">
                    <pre className="max-h-120 overflow-auto whitespace-pre-wrap text-xs leading-relaxed text-foreground/90">
                      {a.cleaned_content}
                    </pre>
                  </div>
                ) : (
                  <div className="flex flex-col items-center gap-2 py-8 text-center text-muted-foreground">
                    <FileText className="size-8" />
                    <p className="text-sm">
                      No cleaned article content available.
                    </p>
                  </div>
                )}
              </CardContent>
            </Card>
          </motion.div>
        </TabsContent>

        {/* IOCs */}
        <TabsContent value="iocs" className="mt-4">
          <motion.div
            variants={tabContentVariants}
            initial="initial"
            animate="animate"
            transition={ease}
          >
            <Card className="border border-border shadow-sm">
              <CardContent className="p-0">
                {iocs.length === 0 ? (
                  <div className="flex flex-col items-center gap-2 p-12 text-center text-muted-foreground">
                    <Target className="size-8" />
                    <p className="text-sm">
                      No IOCs extracted from this article.
                    </p>
                  </div>
                ) : (
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Type</TableHead>
                        <TableHead>Value</TableHead>
                        <TableHead>Method</TableHead>
                        <TableHead>Confidence</TableHead>
                        <TableHead>First Seen</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {iocs.map((ioc) => (
                        <TableRow key={ioc.id}>
                          <TableCell>
                            <Badge variant="secondary" className="text-xs">
                              {ioc.ioc_type}
                            </Badge>
                          </TableCell>
                          <TableCell>
                            <CopyableValue value={ioc.value} />
                          </TableCell>
                          <TableCell className="text-xs text-muted-foreground">
                            {ioc.extraction_method}
                          </TableCell>
                          <TableCell className="text-xs">
                            {ioc.confidence != null
                              ? `${(ioc.confidence * 100).toFixed(0)}%`
                              : "—"}
                          </TableCell>
                          <TableCell className="text-xs text-muted-foreground">
                            {formatDateSafe(ioc.first_seen_at, "MMM d, yyyy")}
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                )}
              </CardContent>
            </Card>
          </motion.div>
        </TabsContent>

        {/* CVEs */}
        <TabsContent value="cves" className="mt-4">
          <motion.div
            variants={tabContentVariants}
            initial="initial"
            animate="animate"
            transition={ease}
          >
            <Card className="border border-border shadow-sm">
              <CardContent className="p-0">
                {cves.length === 0 ? (
                  <div className="flex flex-col items-center gap-2 p-12 text-center text-muted-foreground">
                    <Bug className="size-8" />
                    <p className="text-sm">
                      No CVEs associated with this article.
                    </p>
                  </div>
                ) : (
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>CVE ID</TableHead>
                        <TableHead>CVSS</TableHead>
                        <TableHead>EPSS</TableHead>
                        <TableHead>KEV</TableHead>
                        <TableHead>Description</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {cves.map((cve) => (
                        <TableRow key={cve.id}>
                          <TableCell>
                            <a
                              href={`https://nvd.nist.gov/vuln/detail/${cve.cve_id}`}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="inline-flex items-center gap-1 font-mono text-xs font-medium hover:underline"
                            >
                              {cve.cve_id}
                              <ExternalLink className="size-3" />
                            </a>
                          </TableCell>
                          <TableCell>
                            {cve.cvss_base_score != null ? (
                              <Badge
                                variant={
                                  cve.cvss_base_score >= 9
                                    ? "destructive"
                                    : cve.cvss_base_score >= 7
                                      ? "default"
                                      : "secondary"
                                }
                                className="text-xs"
                              >
                                {cve.cvss_base_score.toFixed(1)}
                              </Badge>
                            ) : (
                              "—"
                            )}
                          </TableCell>
                          <TableCell className="text-xs">
                            {cve.epss_score != null
                              ? `${(cve.epss_score * 100).toFixed(1)}%`
                              : "—"}
                          </TableCell>
                          <TableCell>
                            {cve.in_kev ? (
                              <Badge variant="destructive" className="text-xs">
                                KEV
                              </Badge>
                            ) : (
                              <span className="text-xs text-muted-foreground">
                                No
                              </span>
                            )}
                          </TableCell>
                          <TableCell className="max-w-xs text-xs text-muted-foreground">
                            <span className="line-clamp-2">
                              {cve.description ?? "No description"}
                            </span>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                )}
              </CardContent>
            </Card>
          </motion.div>
        </TabsContent>

        {/* Architecture Matches */}
        {s && (
          <TabsContent value="matches" className="mt-4">
            <motion.div
              variants={tabContentVariants}
              initial="initial"
              animate="animate"
              transition={ease}
              className="space-y-4"
            >
              {scoringBreakdown ? (
                <div className="grid gap-4 lg:grid-cols-2">
                  <BreakdownDimensionSection
                    title="Relevance Components"
                    dimension={relevanceBreakdown}
                    toneClass="text-blue-500"
                  />
                  <BreakdownDimensionSection
                    title="Risk Components"
                    dimension={riskBreakdown}
                    toneClass="text-rose-500"
                  />
                </div>
              ) : (
                <Alert>
                  <AlertTriangle className="size-4" />
                  <AlertTitle className="text-sm">Breakdown unavailable</AlertTitle>
                  <AlertDescription className="text-xs">
                    Detailed component breakdown is not available yet for this threat score.
                  </AlertDescription>
                </Alert>
              )}

              <Card className="border border-border shadow-sm">
                <CardHeader className="border-b border-border/70 pb-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <CardTitle className="text-sm">Architecture Matches</CardTitle>
                    <div className="flex flex-wrap items-center gap-1.5">
                      {(scoringBreakdown?.architecture_matches?.types ?? [])
                        .slice(0, 6)
                        .map((type) => (
                          <Badge key={type} variant="outline" className="text-[10px]">
                            {type}
                          </Badge>
                        ))}
                    </div>
                  </div>
                </CardHeader>
                <CardContent className="p-0">
                  {s.matches.length === 0 ? (
                    <div className="flex flex-col items-center gap-2 p-12 text-center text-muted-foreground">
                      <Shield className="size-8" />
                      <p className="text-sm">
                        No architecture matches for this article.
                      </p>
                    </div>
                  ) : (
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead>Zone</TableHead>
                          <TableHead>Asset</TableHead>
                          <TableHead>Match Type</TableHead>
                          <TableHead>Confidence</TableHead>
                          <TableHead>Matched Text</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {s.matches.map((m) => (
                          <TableRow key={m.id}>
                            <TableCell className="text-xs font-medium">
                              {m.zone_name ?? "—"}
                            </TableCell>
                            <TableCell className="text-xs">
                              {m.asset_name ?? "—"}
                            </TableCell>
                            <TableCell>
                              <Badge variant="outline" className="text-xs">
                                {m.match_type.replace(/_/g, " ")}
                              </Badge>
                            </TableCell>
                            <TableCell>
                              <div className="flex items-center gap-2">
                                <Progress
                                  value={m.confidence * 100}
                                  className="h-1.5 w-16"
                                />
                                <span className="text-xs text-muted-foreground">
                                  {(m.confidence * 100).toFixed(0)}%
                                </span>
                              </div>
                            </TableCell>
                            <TableCell className="max-w-xs truncate font-mono text-xs text-muted-foreground">
                              {m.matched_text ?? "—"}
                            </TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  )}
                </CardContent>
              </Card>

              {/* Score Explanation */}
              {(explanationPayload?.score_explanation ?? s.score.score_explanation) && (
                <Card className="mt-4 border border-border shadow-sm">
                  <CardHeader className="border-b border-border/70 pb-2">
                    <CardTitle className="text-sm">Score Explanation</CardTitle>
                  </CardHeader>
                  <CardContent className="pt-3">
                    <ScrollArea className="max-h-72 pr-3">
                      <pre className="whitespace-pre-wrap text-xs text-muted-foreground">
                        {explanationPayload?.score_explanation ?? s.score.score_explanation}
                      </pre>
                    </ScrollArea>
                  </CardContent>
                </Card>
              )}
            </motion.div>
          </TabsContent>
        )}

        {/* Remediation */}
        <TabsContent value="remediation" className="mt-4">
          <motion.div
            variants={tabContentVariants}
            initial="initial"
            animate="animate"
            transition={ease}
            className="space-y-4"
          >
            <Card className="border border-border shadow-sm">
              <CardHeader className="border-b border-border/70">
                <div className="flex items-center justify-between">
                  <div>
                    <CardTitle className="text-sm">Remediation Guidance</CardTitle>
                    <CardDescription>
                      AI-generated remediation referencing HIPAA, NIST 800-53, ISO 27001, CIS Controls, and MITRE D3FEND.
                    </CardDescription>
                  </div>
                  {remediation.data && !remediation.isError && (
                    <div className="flex items-center gap-2">
                      <Badge
                        variant="outline"
                        className={
                          remediation.data.model_name.includes("qwen")
                            ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-400 text-[10px]"
                            : remediation.data.model_name.includes("fallback")
                              ? "border-amber-500/40 bg-amber-500/10 text-amber-400 text-[10px]"
                              : "text-[10px]"
                        }
                      >
                        {remediation.data.model_name.includes("qwen")
                          ? "LLM Generated"
                          : remediation.data.is_edited
                            ? "Manually Edited"
                            : "Template Fallback"}
                      </Badge>
                    </div>
                  )}
                </div>
              </CardHeader>
              <CardContent className="pt-4">
                {remediation.isLoading ? (
                  <div className="flex items-center gap-2 text-sm text-muted-foreground py-8 justify-center">
                    <Loader2 className="size-4 animate-spin" />
                    Loading remediation...
                  </div>
                ) : remediation.isError || !remediation.data ? (
                  <div className="flex flex-col items-center gap-4 py-10 text-center">
                    <div className="flex h-12 w-12 items-center justify-center rounded-full bg-muted">
                      <Shield className="size-6 text-muted-foreground" />
                    </div>
                    <div>
                      <p className="text-sm font-medium">No remediation generated yet</p>
                      <p className="mt-1 text-xs text-muted-foreground max-w-sm">
                        Generate a structured remediation strategy from the extracted CVEs, IOCs, and ATT&CK techniques with healthcare compliance mapping.
                      </p>
                    </div>
                    {canManageGuidance ? (
                      <Button
                        size="sm"
                        onClick={onGenerateRemediation}
                        disabled={generateRemediation.isPending}
                      >
                        {generateRemediation.isPending ? (
                          <Loader2 className="mr-2 size-4 animate-spin" />
                        ) : (
                          <Shield className="mr-2 size-4" />
                        )}
                        Generate Remediation
                      </Button>
                    ) : (
                      <p className="text-xs text-muted-foreground">
                        Read-only role: remediation can only be generated by an analyst or admin.
                      </p>
                    )}
                  </div>
                ) : (
                  <div className="space-y-3">
                    {/* Metadata row */}
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                        <Badge variant="secondary" className="text-[10px]">
                          {remediation.data.is_edited ? "Edited" : "Auto-generated"}
                        </Badge>
                        <span>
                          Generated{" "}
                          {formatDateSafe(remediation.data.generated_at, "MMM d, yyyy HH:mm")}
                        </span>
                        {remediation.data.confidence != null && (
                          <Badge
                            variant="outline"
                            className={
                              remediation.data.confidence >= 0.7
                                ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-400 text-[10px]"
                                : remediation.data.confidence >= 0.5
                                  ? "border-amber-500/40 bg-amber-500/10 text-amber-400 text-[10px]"
                                  : "border-red-500/40 bg-red-500/10 text-red-400 text-[10px]"
                            }
                          >
                            {(remediation.data.confidence * 100).toFixed(0)}% confidence
                          </Badge>
                        )}
                      </div>

                      <div className="flex items-center gap-2">
                        {!isEditingRemediation && canManageGuidance ? (
                          <>
                            <Button
                              size="sm"
                              variant="outline"
                              className="h-7 text-xs"
                              onClick={() => setShowRegenOptions((prev) => !prev)}
                            >
                              <Settings2 className="mr-1.5 size-3.5" />
                              Regenerate
                            </Button>
                            <Button
                              size="sm"
                              variant="outline"
                              className="h-7 text-xs"
                              onClick={() => setIsEditingRemediation(true)}
                            >
                              <Edit className="mr-1.5 size-3.5" />
                              Edit
                            </Button>
                          </>
                        ) : isEditingRemediation && canManageGuidance ? (
                          <>
                            <Button
                              size="sm"
                              variant="outline"
                              className="h-7 text-xs"
                              onClick={() => {
                                setIsEditingRemediation(false);
                                setRemediationDraft(remediation.data.content);
                              }}
                            >
                              <X className="mr-1.5 size-3.5" />
                              Cancel
                            </Button>
                            <Button
                              size="sm"
                              className="h-7 text-xs"
                              onClick={onSaveRemediation}
                              disabled={updateRemediation.isPending}
                            >
                              {updateRemediation.isPending ? (
                                <Loader2 className="mr-1.5 size-3.5 animate-spin" />
                              ) : (
                                <Save className="mr-1.5 size-3.5" />
                              )}
                              Save
                            </Button>
                          </>
                        ) : (
                          <Badge variant="outline" className="text-[10px]">
                            Read-only
                          </Badge>
                        )}
                      </div>
                    </div>

                    {/* Regeneration options panel */}
                    <AnimatePresence>
                      {showRegenOptions && canManageGuidance && (
                        <motion.div
                          initial={{ height: 0, opacity: 0 }}
                          animate={{ height: "auto", opacity: 1 }}
                          exit={{ height: 0, opacity: 0 }}
                          transition={{ duration: 0.2 }}
                          className="overflow-hidden"
                        >
                          <div className="rounded-lg border border-border/70 bg-muted/30 p-4 space-y-4">
                            <div className="flex items-center justify-between">
                              <p className="text-xs font-medium">Regeneration Settings</p>
                              <Button
                                size="sm"
                                variant="ghost"
                                className="h-6 w-6 p-0"
                                onClick={() => setShowRegenOptions(false)}
                              >
                                <X className="size-3.5" />
                              </Button>
                            </div>
                            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                              <div className="space-y-2">
                                <Label className="text-xs">
                                  Max Tokens: <span className="font-mono text-primary">{regenMaxTokens}</span>
                                </Label>
                                <Slider
                                  value={[regenMaxTokens]}
                                  onValueChange={([v]) => setRegenMaxTokens(v)}
                                  min={200}
                                  max={2000}
                                  step={50}
                                />
                                <p className="text-[10px] text-muted-foreground">
                                  Controls response length. Higher = more detail.
                                </p>
                              </div>
                              <div className="space-y-2">
                                <Label className="text-xs">
                                  Temperature: <span className="font-mono text-primary">{regenTemperature.toFixed(2)}</span>
                                </Label>
                                <Slider
                                  value={[regenTemperature]}
                                  onValueChange={([v]) => setRegenTemperature(v)}
                                  min={0}
                                  max={1}
                                  step={0.05}
                                />
                                <p className="text-[10px] text-muted-foreground">
                                  Controls creativity. Lower = more deterministic.
                                </p>
                              </div>
                            </div>
                            <Button
                              size="sm"
                              onClick={onRegenerateRemediation}
                              disabled={regenerateRemediation.isPending}
                              className="w-full"
                            >
                              {regenerateRemediation.isPending ? (
                                <Loader2 className="mr-2 size-4 animate-spin" />
                              ) : (
                                <RefreshCw className="mr-2 size-4" />
                              )}
                              Regenerate with these settings
                            </Button>
                          </div>
                        </motion.div>
                      )}
                    </AnimatePresence>

                    <Separator />

                    {/* Quality warning banner */}
                    {remediation.data.needs_review && (
                      <div className="rounded-md border border-amber-500/40 bg-amber-500/10 px-4 py-3 text-sm">
                        {remediation.data.quality_flags?.some(
                          (f) => f.code === "llm_unavailable",
                        ) ? (
                          <p className="font-semibold text-amber-400">
                            LLM was unavailable — this is a generic template, not threat-specific guidance.
                            Click <span className="underline">Regenerate</span> once Ollama is running.
                          </p>
                        ) : (
                          <p className="text-amber-400">
                            This remediation has quality flags and needs review before acting on it.
                          </p>
                        )}
                        {remediation.data.quality_flags &&
                          remediation.data.quality_flags.length > 0 && (
                            <ul className="mt-1 list-disc pl-4 text-xs text-amber-300/80">
                              {remediation.data.quality_flags.map((f, i) => (
                                <li key={i}>{f.detail}</li>
                              ))}
                            </ul>
                          )}
                      </div>
                    )}

                    {/* Content: edit mode or markdown render */}
                    {isEditingRemediation && canManageGuidance ? (
                      <Textarea
                        value={remediationDraft}
                        onChange={(e) => setRemediationDraft(e.target.value)}
                        className="min-h-80 font-mono text-xs leading-relaxed"
                      />
                    ) : (
                      <div className="prose prose-sm prose-invert max-w-none prose-headings:text-foreground prose-headings:font-semibold prose-h3:text-sm prose-h3:mt-5 prose-h3:mb-2 prose-p:text-foreground/85 prose-p:leading-relaxed prose-li:text-foreground/85 prose-strong:text-foreground prose-ul:my-1 prose-ol:my-1">
                        <Markdown>{remediation.data.content}</Markdown>
                      </div>
                    )}
                  </div>
                )}
              </CardContent>
            </Card>
          </motion.div>
        </TabsContent>
      </Tabs>
    </motion.div>
  );
}

