"use client";

import { ArrowRight, Database, Sparkles, type LucideIcon } from "lucide-react";
import { motion } from "motion/react";
import Link from "next/link";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

interface DataTableEmptyStateProps {
  title: string;
  description: string;
  badgeLabel?: string;
  actionLabel?: string;
  actionHref?: string;
  onAction?: () => void;
  actionDisabled?: boolean;
  actionIcon?: LucideIcon;
  className?: string;
}

function TableIllustration() {
  return (
    <div className="relative mx-auto aspect-[16/11] w-full max-w-[300px]">
      <motion.div
        aria-hidden
        className="absolute inset-8 rounded-[1.4rem] bg-[radial-gradient(circle_at_20%_25%,rgba(45,50,130,0.22),transparent_60%),radial-gradient(circle_at_82%_76%,rgba(58,110,165,0.2),transparent_58%)] blur-2xl"
        animate={{ y: [0, -5, 0], x: [0, 4, 0] }}
        transition={{ duration: 6.2, repeat: Infinity, ease: "easeInOut" }}
      />

      <motion.svg
        viewBox="0 0 440 300"
        className="relative h-full w-full"
        aria-hidden
        animate={{ y: [0, -4, 0] }}
        transition={{ duration: 5.4, repeat: Infinity, ease: "easeInOut" }}
      >
        <defs>
          <linearGradient id="empty-table-panel" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#FBFCFF" />
            <stop offset="100%" stopColor="#EEF2FE" />
          </linearGradient>
          <linearGradient id="empty-table-core" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#3A6EA5" />
            <stop offset="100%" stopColor="#2D3282" />
          </linearGradient>
        </defs>

        <rect x="12" y="12" width="416" height="276" rx="24" fill="url(#empty-table-panel)" stroke="#D2DBF3" />
        <rect x="46" y="48" width="222" height="184" rx="15" fill="#FFFFFF" stroke="#D3DCF3" />
        <rect x="64" y="67" width="184" height="14" rx="7" fill="#E7EDFE" />
        <rect x="64" y="95" width="184" height="10" rx="5" fill="#D8E1FA" />
        <rect x="64" y="117" width="184" height="10" rx="5" fill="#D8E1FA" />
        <rect x="64" y="139" width="184" height="10" rx="5" fill="#D8E1FA" />
        <rect x="64" y="161" width="102" height="10" rx="5" fill="#D8E1FA" />

        <g stroke="#AAB9E2" strokeWidth="3" strokeDasharray="7 7">
          <path d="M268 140h42" />
        </g>

        <motion.g
          animate={{ y: [0, -4, 0] }}
          transition={{ duration: 4.4, repeat: Infinity, ease: "easeInOut" }}
        >
          <circle cx="336" cy="145" r="48" fill="url(#empty-table-core)" />
          <circle cx="326" cy="135" r="13" fill="#EEF2FF" />
          <path
            d="M338 148l14 14"
            stroke="#EEF2FF"
            strokeWidth="7"
            strokeLinecap="round"
          />
          <rect x="304" y="204" width="66" height="8" rx="4" fill="#CBD8F8" />
        </motion.g>

        <circle cx="286" cy="72" r="8" fill="#3A6EA5" />
        <circle cx="286" cy="220" r="8" fill="#3A6EA5" />
      </motion.svg>
    </div>
  );
}

export function DataTableEmptyState({
  title,
  description,
  badgeLabel = "Data Table",
  actionLabel,
  actionHref,
  onAction,
  actionDisabled = false,
  actionIcon: ActionIcon = Database,
  className,
}: DataTableEmptyStateProps) {
  const hasAction = Boolean(actionLabel && (actionHref || onAction));

  return (
    <motion.div
      initial={{ opacity: 0, y: 16, scale: 0.99 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ duration: 0.4, ease: "easeOut" }}
      className={cn("p-6 md:p-8", className)}
    >
      <motion.div whileHover={{ y: -4 }} transition={{ duration: 0.22, ease: "easeOut" }}>
        <div className="group/card relative overflow-hidden rounded-2xl border border-border/80 bg-card/95 p-6 shadow-[0_26px_60px_-44px_rgba(45,50,130,0.62)] md:p-7">
          <div
            aria-hidden
            className="pointer-events-none absolute inset-0 bg-[linear-gradient(to_right,rgba(255,255,255,0.2)_1px,transparent_1px),linear-gradient(to_bottom,rgba(255,255,255,0.2)_1px,transparent_1px)] bg-[size:28px_28px] opacity-[0.08]"
          />

          <div className="relative grid items-center gap-7 md:grid-cols-[1.2fr_0.8fr]">
            <div className="space-y-4">
              <div className="inline-flex w-fit items-center gap-2 rounded-full border border-primary/20 bg-primary/10 px-3 py-1 text-[0.68rem] font-semibold tracking-[0.08em] text-primary uppercase">
                <Sparkles className="h-3.5 w-3.5" />
                {badgeLabel}
              </div>

              <div className="space-y-2">
                <h3 className="text-pretty text-xl font-semibold tracking-tight text-foreground md:text-2xl">
                  {title}
                </h3>
                <p className="max-w-2xl text-sm leading-relaxed text-muted-foreground md:text-[0.94rem]">
                  {description}
                </p>
              </div>

              {hasAction && (
                <motion.div whileHover={{ scale: 1.02 }} whileTap={{ scale: 0.98 }} className="pt-1">
                  {actionHref ? (
                    <Button
                      asChild
                      size="lg"
                      className="h-11 rounded-xl px-5 text-sm font-semibold shadow-[0_14px_30px_-18px_rgba(45,50,130,0.72)]"
                    >
                      <Link href={actionHref}>
                        <ActionIcon className="h-4 w-4" />
                        {actionLabel}
                        <ArrowRight className="h-4 w-4 transition-transform duration-300 group-hover/button:translate-x-0.5" />
                      </Link>
                    </Button>
                  ) : (
                    <Button
                      type="button"
                      size="lg"
                      onClick={onAction}
                      disabled={actionDisabled}
                      className="h-11 rounded-xl px-5 text-sm font-semibold shadow-[0_14px_30px_-18px_rgba(45,50,130,0.72)]"
                    >
                      <ActionIcon className="h-4 w-4" />
                      {actionLabel}
                      <ArrowRight className="h-4 w-4 transition-transform duration-300 group-hover/button:translate-x-0.5" />
                    </Button>
                  )}
                </motion.div>
              )}
            </div>

            <div className="transition-transform duration-500 group-hover/card:-translate-y-1">
              <TableIllustration />
            </div>
          </div>
        </div>
      </motion.div>
    </motion.div>
  );
}
