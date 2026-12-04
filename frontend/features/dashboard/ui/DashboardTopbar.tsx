"use client";

import Link from "next/link";
import * as React from "react";
import { CalendarDays } from "lucide-react";
import {
  Breadcrumb,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbList,
  BreadcrumbPage,
  BreadcrumbSeparator,
} from "@/components/ui/breadcrumb";
import { Badge } from "@/components/ui/badge";
import { useAuthStore } from "@/features/auth/store";
import { getRoleHomeRoute } from "@/features/dashboard/lib/role-routes";
import { ThemeToggle } from "@/components/theme-toggle";
import { usePathname } from "next/navigation";

const segmentLabels: Record<string, string> = {
  admin: "Admin",
  analyst: "Analyst",
  viewer: "Viewer",
  users: "User Management",
  profile: "Profile",
  chatbot: "Chatbot",
  architecture: "Architecture",
  threats: "Threat Radar",
  iocs: "IOC Explorer",
  tickets: "Tickets",
  settings: "Settings",
  "document-builder": "Document Builder",
};

function formatSegmentLabel(segment: string): string {
  if (segmentLabels[segment]) return segmentLabels[segment];
  return segment
    .split("-")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

export function DashboardTopbar() {
  const pathname = usePathname();
  const user = useAuthStore((state) => state.user);
  const role = user?.role ?? "viewer";

  const segments = pathname.split("/").filter(Boolean).slice(1);
  const breadcrumbs = segments.map((segment, index) => ({
    label: formatSegmentLabel(segment),
    href: `/dashboard/${segments.slice(0, index + 1).join("/")}`,
  }));
  const leafCrumbs = segments[0] === role ? breadcrumbs.slice(1) : breadcrumbs;

  const formattedDate = new Intl.DateTimeFormat("en-US", {
    dateStyle: "medium",
  }).format(new Date());

  return (
    <header className="sticky top-0 z-20 border-b border-border/70 bg-background/95 backdrop-blur supports-backdrop-filter:bg-background/80">
      <div className="flex h-14 items-center justify-between gap-3 px-4 sm:px-6">
        <div className="flex min-w-0 items-center gap-2">
          <Breadcrumb>
            <BreadcrumbList>
              <BreadcrumbItem>
                <BreadcrumbLink asChild>
                  <Link href={getRoleHomeRoute(role)}>
                    {formatSegmentLabel(role)}
                  </Link>
                </BreadcrumbLink>
              </BreadcrumbItem>

              {leafCrumbs.map((item, index) => {
                const isLast = index === leafCrumbs.length - 1;

                return (
                  <React.Fragment key={item.href}>
                    <BreadcrumbSeparator />
                    <BreadcrumbItem>
                      {isLast ? (
                        <BreadcrumbPage>{item.label}</BreadcrumbPage>
                      ) : (
                        <BreadcrumbLink asChild>
                          <Link href={item.href}>{item.label}</Link>
                        </BreadcrumbLink>
                      )}
                    </BreadcrumbItem>
                  </React.Fragment>
                );
              })}
            </BreadcrumbList>
          </Breadcrumb>
        </div>

        <div className="flex items-center gap-2">
          <ThemeToggle />
          <div className="hidden items-center gap-2 sm:flex">
            <Badge variant="outline" className="capitalize">
              {role}
            </Badge>
            <Badge variant="secondary">
              <CalendarDays className="size-3.5" />
              {formattedDate}
            </Badge>
          </div>
        </div>
      </div>
    </header>
  );
}
