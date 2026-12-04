"use client";

import { ArrowRight, Bot, ShieldCheck, Upload } from "lucide-react";
import { motion } from "motion/react";
import Link from "next/link";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";

function ArchitectureUploadIllustration() {
  return (
    <div className="relative mx-auto aspect-[16/11] w-full max-w-[430px]">
      <motion.div
        aria-hidden
        className="absolute inset-8 rounded-[2rem] bg-[radial-gradient(circle_at_20%_20%,rgba(45,50,130,0.25),transparent_56%),radial-gradient(circle_at_82%_76%,rgba(58,110,165,0.22),transparent_58%)] blur-2xl"
        animate={{ y: [0, -8, 0], x: [0, 4, 0] }}
        transition={{ duration: 7, repeat: Infinity, ease: "easeInOut" }}
      />

      <motion.svg
        viewBox="0 0 560 390"
        className="relative h-full w-full"
        aria-hidden
        animate={{ y: [0, -6, 0] }}
        transition={{ duration: 6, repeat: Infinity, ease: "easeInOut" }}
      >
        <defs>
          <linearGradient id="guard-panel" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#FBFCFF" />
            <stop offset="100%" stopColor="#EEF2FE" />
          </linearGradient>
          <linearGradient id="guard-core" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#3A6EA5" />
            <stop offset="100%" stopColor="#2D3282" />
          </linearGradient>
        </defs>

        <rect
          x="18"
          y="18"
          width="524"
          height="354"
          rx="30"
          fill="url(#guard-panel)"
          stroke="#CDD7F3"
        />

        <g>
          <rect x="50" y="70" width="188" height="250" rx="20" fill="#FFFFFF" stroke="#D6DEF3" />
          <rect x="72" y="98" width="78" height="10" rx="5" fill="#8A96C9" />
          <rect x="72" y="118" width="133" height="8" rx="4" fill="#C7D0EC" />
          <rect x="72" y="137" width="110" height="8" rx="4" fill="#D8DFF4" />
          <rect x="72" y="173" width="144" height="104" rx="16" fill="#EFF3FF" />
          <path d="M144 200v48" stroke="#2D3282" strokeWidth="7" strokeLinecap="round" />
          <path d="M126 220l18-20 18 20" stroke="#2D3282" strokeWidth="7" strokeLinecap="round" strokeLinejoin="round" />
          <rect x="116" y="287" width="56" height="8" rx="4" fill="#A7B4DC" />
        </g>

        <g stroke="#9FAEDB" strokeWidth="3" strokeDasharray="6 6">
          <path d="M238 195h58" />
          <path d="M332 140h62" />
          <path d="M332 250h62" />
        </g>

        <motion.g
          animate={{ y: [0, -5, 0] }}
          transition={{ duration: 4.6, repeat: Infinity, ease: "easeInOut" }}
        >
          <rect x="296" y="122" width="158" height="146" rx="24" fill="url(#guard-core)" />
          <circle cx="375" cy="169" r="22" fill="#EEF2FE" />
          <circle cx="367" cy="166" r="4.5" fill="#2D3282" />
          <circle cx="383" cy="166" r="4.5" fill="#2D3282" />
          <path d="M364 178c7 7 20 7 27 0" stroke="#2D3282" strokeWidth="4" strokeLinecap="round" />
          <rect x="333" y="206" width="84" height="8" rx="4" fill="#DDE5FA" />
          <rect x="346" y="222" width="58" height="8" rx="4" fill="#C9D4F1" />
        </motion.g>

        <motion.g
          animate={{ y: [0, 6, 0] }}
          transition={{ duration: 5.4, repeat: Infinity, ease: "easeInOut" }}
        >
          <circle cx="432" cy="86" r="34" fill="#F2F6FF" stroke="#CCD9F4" />
          <path d="M432 69l15 6v11c0 10-6 18-15 23-9-5-15-13-15-23V75l15-6z" fill="#2D3282" />
          <path d="M425 86l6 6 10-12" stroke="#EFF2FF" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" />
        </motion.g>

        <circle cx="284" cy="104" r="8" fill="#3A6EA5" />
        <circle cx="284" cy="285" r="8" fill="#3A6EA5" />
      </motion.svg>
    </div>
  );
}

export function NoArchitectureGuard() {
  return (
    <div className="relative flex min-h-[calc(100vh-13rem)] flex-1 items-center justify-center overflow-hidden px-4 py-8 md:px-8 md:py-12">
      <div
        aria-hidden
        className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_12%_16%,rgba(45,50,130,0.09),transparent_35%),radial-gradient(circle_at_86%_85%,rgba(58,110,165,0.09),transparent_42%)]"
      />

      <motion.div
        className="w-full max-w-6xl"
        initial={{ opacity: 0, y: 24, scale: 0.985 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ duration: 0.55, ease: "easeOut" }}
      >
        <motion.div whileHover={{ y: -5 }} transition={{ duration: 0.25, ease: "easeOut" }}>
          <Card className="relative w-full overflow-hidden rounded-3xl border border-border/80 bg-card/95 py-0 shadow-[0_28px_70px_-45px_rgba(45,50,130,0.55)] backdrop-blur-sm transition-shadow duration-300 hover:shadow-[0_34px_85px_-42px_rgba(45,50,130,0.62)]">
            <div
              aria-hidden
              className="pointer-events-none absolute inset-0 bg-[linear-gradient(to_right,rgba(255,255,255,0.24)_1px,transparent_1px),linear-gradient(to_bottom,rgba(255,255,255,0.24)_1px,transparent_1px)] bg-[size:34px_34px] opacity-[0.08]"
            />

            <div className="relative grid items-center gap-8 px-6 py-8 md:grid-cols-[1.1fr_0.9fr] md:gap-10 md:px-10 md:py-11 xl:px-12 xl:py-12">
              <div className="space-y-6">
                <div className="inline-flex w-fit items-center gap-2 rounded-full border border-primary/20 bg-primary/10 px-3 py-1 text-[0.7rem] font-semibold tracking-[0.08em] text-primary uppercase">
                  <ShieldCheck className="h-3.5 w-3.5" />
                  Architecture Context Missing
                </div>

                <div className="space-y-3">
                  <h2 className="max-w-2xl text-balance text-2xl font-semibold tracking-tight text-foreground md:text-3xl xl:text-4xl">
                    Unlock Your AI Security Copilot With Architecture Upload
                  </h2>
                  <p className="max-w-2xl text-sm leading-relaxed text-muted-foreground md:text-base">
                    Upload your infrastructure architecture to enable high-confidence,
                    context-aware chatbot analysis. The assistant will tailor every
                    response to your zones, assets, and service exposure.
                  </p>
                </div>

                <div className="grid gap-2 text-xs text-muted-foreground sm:grid-cols-2">
                  <p className="inline-flex items-center gap-2 rounded-lg border border-border/70 bg-background/65 px-3 py-2">
                    <Bot className="h-3.5 w-3.5 text-primary" />
                    Personalized AI investigation answers
                  </p>
                  <p className="inline-flex items-center gap-2 rounded-lg border border-border/70 bg-background/65 px-3 py-2">
                    <ShieldCheck className="h-3.5 w-3.5 text-primary" />
                    Better risk and exposure interpretation
                  </p>
                </div>

                <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
                  <motion.div whileHover={{ scale: 1.03 }} whileTap={{ scale: 0.98 }}>
                    <Button
                      asChild
                      size="lg"
                      className="h-12 min-w-[255px] rounded-xl px-6 text-sm font-semibold shadow-[0_14px_35px_-18px_rgba(45,50,130,0.75)]"
                    >
                      <Link href="/dashboard/architecture">
                        <Upload className="h-4 w-4" />
                        Upload Architecture Now
                        <ArrowRight className="h-4 w-4 transition-transform duration-300 group-hover/button:translate-x-0.5" />
                      </Link>
                    </Button>
                  </motion.div>
                  <p className="text-xs text-muted-foreground">
                    Setup takes under 2 minutes and immediately activates guided
                    analysis.
                  </p>
                </div>
              </div>

              <motion.div
                className="transition-transform duration-500 group-hover/card:-translate-y-1"
                animate={{ x: [0, 3, 0] }}
                transition={{ duration: 6.5, repeat: Infinity, ease: "easeInOut" }}
              >
                <ArchitectureUploadIllustration />
              </motion.div>
            </div>
          </Card>
        </motion.div>
      </motion.div>
    </div>
  );
}
