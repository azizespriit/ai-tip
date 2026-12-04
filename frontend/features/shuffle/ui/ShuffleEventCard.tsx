"use client";

import React from "react";
import { motion } from "framer-motion";
import {
  Activity,
  Bug,
  CheckCheck,
  Copy,
  Globe,
  Hash,
  Network,
  Server,
  Shield,
  ShieldAlert,
  Terminal,
  Wifi,
  WifiOff,
  Zap,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { cardVariants } from "@/lib/motion";
import type { ShuffleEvent } from "../types";

function fmtAbs(iso: string) {
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleString();
}

function fmtRel(iso: string) {
  const s = Math.floor((Date.now() - new Date(iso).getTime()) / 1000);
  if (s < 60) return `${s}s ago`;
  const m = Math.floor(s / 60);
  if (m < 60) return `${m}m ago`;
  const h = Math.floor(m / 60);
  return h < 24 ? `${h}h ago` : `${Math.floor(h / 24)}d ago`;
}

function classifyIP(ip: string): "private" | "link-local" | "ipv6" | "public" {
  if (ip.includes(":"))
    return ip.toLowerCase().startsWith("fe80") ? "link-local" : "ipv6";
  const parts = ip.split(".").map(Number);
  const [a, b] = parts;
  if (a === 10) return "private";
  if (a === 172 && b >= 16 && b <= 31) return "private";
  if (a === 192 && b === 168) return "private";
  if (a === 169 && b === 254) return "link-local";
  return "public";
}

function CopyButton({ text }: { text: string }) {
  const [done, setDone] = React.useState(false);
  return (
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger asChild>
          <button
            onClick={() =>
              navigator.clipboard.writeText(text).then(() => {
                setDone(true);
                setTimeout(() => setDone(false), 1500);
              })
            }
            className="inline-flex h-5 w-5 items-center justify-center rounded text-muted-foreground hover:text-foreground hover:bg-muted transition-colors"
          >
            {done ? (
              <CheckCheck className="h-3 w-3 text-emerald-500" />
            ) : (
              <Copy className="h-3 w-3" />
            )}
          </button>
        </TooltipTrigger>
        <TooltipContent side="top" className="text-[11px]">
          {done ? "Copied!" : "Copy"}
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}

const SEV: Record<string, { border: string; badge: string }> = {
  critical: {
    border: "border-l-red-600",
    badge: "bg-red-500/15 text-red-500 border-red-500/30",
  },
  high: {
    border: "border-l-orange-500",
    badge: "bg-orange-500/15 text-orange-500 border-orange-500/30",
  },
  medium: {
    border: "border-l-amber-500",
    badge: "bg-amber-500/15 text-amber-500 border-amber-500/30",
  },
  low: {
    border: "border-l-sky-500",
    badge: "bg-sky-500/15 text-sky-500 border-sky-500/30",
  },
  info: {
    border: "border-l-blue-500",
    badge: "bg-blue-500/15 text-blue-500 border-blue-500/30",
  },
};
function getSev(level?: string) {
  return (
    SEV[level?.toLowerCase() ?? ""] ?? {
      border: "border-l-border",
      badge: "bg-muted text-muted-foreground border-border",
    }
  );
}

type EType =
  | "threat-alert"
  | "endpoint-scan"
  | "watcher-alert"
  | "ip-analysis"
  | "iris-case"
  | "ssh-action"
  | "unknown";

function detectType(p: ShuffleEvent["payload"]): EType {
  if (p.alert) return "threat-alert";
  if (p.ip_addresses || p.malware_signature) return "endpoint-scan";
  if (p["$exec"]) return "watcher-alert";
  if (p["$disable_user_"]) return "ip-analysis";
  if (p["$iris_v2_1"]) return "iris-case";
  if (p["$shuffle_tools_1"]) return "ssh-action";
  return "unknown";
}

const TYPE_META: Record<
  EType,
  { icon: React.ReactNode; label: string; cls: string }
> = {
  "threat-alert": {
    icon: <ShieldAlert className="h-3 w-3" />,
    label: "Threat Alert",
    cls: "bg-red-500/10 text-red-400 border-red-500/20",
  },
  "endpoint-scan": {
    icon: <Network className="h-3 w-3" />,
    label: "Endpoint Scan",
    cls: "bg-purple-500/10 text-purple-400 border-purple-500/20",
  },
  "watcher-alert": {
    icon: <Activity className="h-3 w-3" />,
    label: "Watcher Alert",
    cls: "bg-amber-500/10 text-amber-400 border-amber-500/20",
  },
  "ip-analysis": {
    icon: <Globe className="h-3 w-3" />,
    label: "IP Analysis",
    cls: "bg-orange-500/10 text-orange-400 border-orange-500/20",
  },
  "iris-case": {
    icon: <Zap className="h-3 w-3" />,
    label: "IRIS Case",
    cls: "bg-sky-500/10 text-sky-400 border-sky-500/20",
  },
  "ssh-action": {
    icon: <Terminal className="h-3 w-3" />,
    label: "SSH Action",
    cls: "bg-slate-500/10 text-slate-400 border-slate-500/20",
  },
  unknown: {
    icon: <Bug className="h-3 w-3" />,
    label: "Unknown",
    cls: "bg-muted text-muted-foreground border-border",
  },
};

function IPBadge({ ip }: { ip: string }) {
  const kind = classifyIP(ip);
  type IPKind = "private" | "link-local" | "ipv6" | "public";
  const cfg: Record<
    IPKind,
    { cls: string; Icon: React.ElementType; tip: string }
  > = {
    private: {
      cls: "bg-emerald-500/10 text-emerald-400 border-emerald-500/25",
      Icon: Server,
      tip: "Private",
    },
    "link-local": {
      cls: "bg-slate-500/10 text-slate-400 border-slate-500/25",
      Icon: WifiOff,
      tip: "Link-local",
    },
    ipv6: {
      cls: "bg-indigo-500/10 text-indigo-400 border-indigo-500/25",
      Icon: Wifi,
      tip: "IPv6",
    },
    public: {
      cls: "bg-amber-500/10 text-amber-400 border-amber-500/25",
      Icon: Globe,
      tip: "Public",
    },
  };
  const { cls, Icon, tip } = cfg[kind];
  return (
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger asChild>
          <span
            className={`inline-flex items-center gap-1 rounded-md border px-2 py-0.5 font-mono text-[11px] ${cls}`}
          >
            <Icon className="h-3 w-3 shrink-0" />
            {ip}
          </span>
        </TooltipTrigger>
        <TooltipContent side="top" className="text-[11px]">
          {tip}
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}

function Heading({ icon, title }: { icon: React.ReactNode; title: string }) {
  return (
    <div className="flex items-center gap-1.5 mb-2 text-[10px] font-semibold uppercase tracking-widest text-muted-foreground">
      {icon}
      {title}
    </div>
  );
}

export function ShuffleEventCard({
  event,
  index = 0,
}: {
  event: ShuffleEvent;
  index?: number;
}) {
  const p = event.payload;
  const exec = p["$exec"];
  const iris = p["$iris_v2_1"];
  const abuser = p["$disable_user_"];
  const tools = p["$shuffle_tools_1"];
  const iocs = p["$change_me"] as unknown[][][] | undefined;
  const alert = p.alert;
  const ipList = p.ip_addresses;
  const sigHash = p.malware_signature;

  const eType = detectType(p);
  const meta = TYPE_META[eType];
  const severity =
    typeof alert?.severity === "string" ? alert.severity : undefined;
  const sev = getSev(severity);

  const title =
    exec?.watch_id ??
    (typeof alert?.rule_id === "string" ? alert.rule_id : undefined) ??
    (sigHash ? "Malware Signature Detected" : undefined) ??
    (ipList?.length
      ? `${ipList.length} IP${ipList.length > 1 ? "s" : ""} Reported`
      : undefined) ??
    "Workflow Event";

  const subTime =
    exec?.triggered_time ??
    (typeof alert?.timestamp === "string" ? alert.timestamp : undefined) ??
    null;

  return (
    <motion.div
      variants={cardVariants}
      initial="initial"
      animate="animate"
      exit="exit"
      transition={{
        duration: 0.22,
        ease: [0.22, 1, 0.36, 1],
        delay: index * 0.035,
      }}
      whileHover={{ y: -1, transition: { duration: 0.12 } }}
    >
      <Card
        className={`relative overflow-hidden border border-l-2 bg-card shadow-sm transition-shadow hover:shadow-md ${sev.border}`}
      >
        <CardHeader className="pb-2 pt-3 px-4">
          <div className="flex items-start justify-between gap-2 flex-wrap">
            <div className="flex items-center gap-1.5 flex-wrap">
              <span
                className={`inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-[11px] font-medium ${meta.cls}`}
              >
                {meta.icon}
                {meta.label}
              </span>
              {severity && (
                <span
                  className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[10px] font-bold tracking-wide ${sev.badge}`}
                >
                  {severity.toUpperCase()}
                </span>
              )}
            </div>
            <div className="flex items-center gap-1.5 shrink-0">
              <TooltipProvider>
                <Tooltip>
                  <TooltipTrigger asChild>
                    <span className="cursor-default font-mono text-[11px] text-muted-foreground">
                      #{String(event.id).slice(0, 8)}
                    </span>
                  </TooltipTrigger>
                  <TooltipContent side="top" className="font-mono text-[11px]">
                    {String(event.id)}
                  </TooltipContent>
                </Tooltip>
              </TooltipProvider>
              <CopyButton text={String(event.id)} />
              <span className="text-[11px] text-muted-foreground">
                {fmtRel(event.received_at)}
              </span>
            </div>
          </div>
          <p className="mt-1.5 text-sm font-semibold leading-snug text-foreground">
            {title}
          </p>
          {subTime && (
            <p className="text-[11px] text-muted-foreground mt-0.5">
              {fmtAbs(subTime)}
            </p>
          )}
          {exec && (
            <p className="text-[11px] text-muted-foreground">
              window {exec.window} · threshold {exec.threshold}
            </p>
          )}
        </CardHeader>

        <CardContent className="px-4 pb-4 space-y-4 text-xs">
          {/* Endpoint scan */}
          {(ipList?.length || sigHash) && (
            <section className="space-y-3">
              {ipList && ipList.length > 0 && (
                <div>
                  <Heading
                    icon={<Network className="h-3.5 w-3.5" />}
                    title={`IP Addresses (${ipList.length})`}
                  />
                  <div className="flex flex-wrap gap-1.5">
                    {ipList.map((ip) => (
                      <IPBadge key={ip} ip={ip} />
                    ))}
                  </div>
                </div>
              )}
              {sigHash && (
                <div>
                  <Heading
                    icon={<Hash className="h-3.5 w-3.5" />}
                    title="Malware Signature"
                  />
                  <div className="flex items-center gap-2 rounded-md border border-red-500/25 bg-red-500/5 px-3 py-2">
                    <Bug className="h-4 w-4 shrink-0 text-red-400" />
                    <span className="flex-1 break-all font-mono text-[11px] text-red-400">
                      {sigHash}
                    </span>
                    <CopyButton text={sigHash} />
                  </div>
                </div>
              )}
            </section>
          )}

          {/* Threat alert */}
          {alert && (
            <section>
              <Heading
                icon={<ShieldAlert className="h-3.5 w-3.5" />}
                title="Alert Details"
              />
              <div className="space-y-1.5 rounded-md border border-border/60 bg-muted/40 px-3 py-2.5">
                {typeof alert.description === "string" && alert.description && (
                  <p className="font-medium text-foreground">
                    {alert.description}
                  </p>
                )}
                <div className="grid grid-cols-2 gap-x-4 gap-y-1 text-muted-foreground">
                  {alert.target_ip && (
                    <p>
                      Target:{" "}
                      <span className="font-mono text-foreground">
                        {String(alert.target_ip)}
                      </span>
                    </p>
                  )}
                  {alert.attacker_ip && (
                    <p>
                      Attacker:{" "}
                      <span className="font-mono text-foreground">
                        {String(alert.attacker_ip)}
                      </span>
                    </p>
                  )}
                  {typeof alert.request_url === "string" &&
                    alert.request_url && (
                      <p className="col-span-2 break-all">
                        URL:{" "}
                        <span className="font-mono text-foreground">
                          {alert.request_url}
                        </span>
                      </p>
                    )}
                </div>
                {typeof alert.mitre_technique === "string" &&
                  alert.mitre_technique && (
                    <div className="flex items-center gap-2 pt-0.5">
                      <span className="text-muted-foreground">MITRE:</span>
                      <span className="inline-flex items-center gap-1 rounded-md border border-border bg-background px-2 py-0.5 font-mono text-[11px]">
                        <Shield className="h-3 w-3 text-muted-foreground" />
                        {alert.mitre_technique}
                      </span>
                      <a
                        href={`https://attack.mitre.org/techniques/${alert.mitre_technique.replace(".", "/")}`}
                        target="_blank"
                        rel="noreferrer"
                        className="text-[11px] text-sky-500 hover:underline"
                      >
                        ↗ ATT&CK
                      </a>
                    </div>
                  )}
              </div>
            </section>
          )}

          {/* Watcher alerts */}
          {exec?.alerts && exec.alerts.length > 0 && (
            <section>
              <Heading
                icon={<Activity className="h-3.5 w-3.5" />}
                title={`Watcher Alerts (${exec.alerts.length})`}
              />
              <div className="space-y-1.5">
                {exec.alerts.map((a, i) => (
                  <div
                    key={i}
                    className="flex flex-wrap items-center gap-2 rounded-md border border-border/60 bg-muted/40 px-3 py-2"
                  >
                    <span className="font-mono font-medium text-foreground">
                      {a.user}
                    </span>
                    <span className="text-muted-foreground">—</span>
                    <span className="text-muted-foreground">
                      {a.count} event{a.count !== 1 ? "s" : ""} from{" "}
                      {a.sources.map((s) => s.source).join(", ")}
                    </span>
                  </div>
                ))}
              </div>
            </section>
          )}

          {/* Parsed IOCs */}
          {Array.isArray(iocs) && iocs.flat().length > 0 && (
            <>
              <Separator />
              <section>
                <Heading
                  icon={<Hash className="h-3.5 w-3.5" />}
                  title="Parsed IOCs"
                />
                <div className="flex flex-wrap gap-1.5">
                  {(
                    iocs.flat() as unknown[] as {
                      data: string;
                      data_type: string;
                      is_private_ip?: boolean;
                    }[]
                  ).map((e, i) => (
                    <Badge
                      key={i}
                      variant="outline"
                      className="gap-1 font-mono text-[11px]"
                    >
                      <span className="text-muted-foreground">
                        {e.data_type}:
                      </span>
                      {e.data}
                      {e.is_private_ip && (
                        <span className="text-muted-foreground">(priv)</span>
                      )}
                    </Badge>
                  ))}
                </div>
              </section>
            </>
          )}

          {/* AbuseIPDB */}
          {abuser?.body && (
            <>
              <Separator />
              <section>
                <Heading
                  icon={<Globe className="h-3.5 w-3.5" />}
                  title={`AbuseIPDB — ${abuser.body.analyzerName ?? "Analyzer"}`}
                />
                <div className="space-y-1.5 rounded-md border border-border/60 bg-muted/40 px-3 py-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-foreground">
                      {abuser.body.data}
                    </span>
                    <span
                      className={
                        abuser.body.status === "Success"
                          ? "text-emerald-500"
                          : "text-amber-500"
                      }
                    >
                      {abuser.body.status}
                    </span>
                  </div>
                  {(abuser.body.report?.summary?.taxonomies ?? []).length >
                    0 && (
                    <div className="flex flex-wrap gap-1 pt-0.5">
                      {abuser.body.report!.summary!.taxonomies!.map((t, i) => (
                        <span
                          key={i}
                          className="inline-flex items-center gap-1 rounded-full border border-border bg-background px-2 py-0.5 text-[11px]"
                        >
                          {t.predicate}: {String(t.value)}
                        </span>
                      ))}
                    </div>
                  )}
                  {abuser.body.report?.full?.values?.[0]?.data && (
                    <div className="grid grid-cols-2 gap-x-4 gap-y-0.5 pt-1 text-muted-foreground">
                      {(
                        [
                          [
                            "Score",
                            abuser.body.report.full.values[0].data
                              .abuseConfidenceScore,
                          ],
                          [
                            "ISP",
                            abuser.body.report.full.values[0].data.isp ?? "—",
                          ],
                          [
                            "Country",
                            abuser.body.report.full.values[0].data
                              .countryName ?? "—",
                          ],
                          [
                            "Reports",
                            abuser.body.report.full.values[0].data.totalReports,
                          ],
                        ] as [string, unknown][]
                      ).map(([k, v]) => (
                        <p key={k}>
                          <span className="text-foreground">{k}: </span>
                          {String(v)}
                        </p>
                      ))}
                    </div>
                  )}
                </div>
              </section>
            </>
          )}

          {/* SSH */}
          {tools && tools.length > 0 && (
            <>
              <Separator />
              <section>
                <Heading
                  icon={<Terminal className="h-3.5 w-3.5" />}
                  title="SSH Action"
                />
                {tools.map((t, i) => (
                  <div
                    key={i}
                    className="rounded-md border border-slate-700/60 bg-slate-900/70 px-3 py-2 space-y-1 font-mono text-[11px]"
                  >
                    <span
                      className={
                        t.success === "true"
                          ? "text-emerald-400"
                          : "text-red-400"
                      }
                    >
                      {t.success === "true" ? "● OK" : "● FAIL"}
                    </span>
                    {t.output && (
                      <p className="whitespace-pre-wrap text-slate-300">
                        {t.output}
                      </p>
                    )}
                    {t.error_logs && (
                      <p className="whitespace-pre-wrap text-red-400">
                        {t.error_logs}
                      </p>
                    )}
                  </div>
                ))}
              </section>
            </>
          )}

          {/* IRIS Case */}
          {iris?.body?.data && (
            <>
              <Separator />
              <section>
                <Heading
                  icon={<Zap className="h-3.5 w-3.5" />}
                  title="IRIS Case Created"
                />
                <div className="space-y-1.5 rounded-md border border-sky-500/25 bg-sky-500/5 px-3 py-2.5">
                  <p className="font-semibold text-foreground">
                    {iris.body.data.case_name}
                  </p>
                  <div className="grid grid-cols-2 gap-x-4 text-muted-foreground">
                    <p>
                      ID:{" "}
                      <span className="text-foreground">
                        #{iris.body.data.case_id}
                      </span>
                    </p>
                    <p>
                      Open:{" "}
                      <span className="text-foreground">
                        {iris.body.data.open_date}
                      </span>
                    </p>
                    <p>
                      Severity:{" "}
                      <span className="text-foreground">
                        {iris.body.data.severity_id}
                      </span>
                    </p>
                  </div>
                  {iris.body.data.case_uuid && (
                    <div className="flex items-center gap-1.5">
                      <span className="font-mono text-[11px] text-muted-foreground">
                        {iris.body.data.case_uuid}
                      </span>
                      <CopyButton text={iris.body.data.case_uuid} />
                    </div>
                  )}
                </div>
              </section>
            </>
          )}
        </CardContent>
      </Card>
    </motion.div>
  );
}
