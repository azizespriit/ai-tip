"use client";

import * as React from "react";
import { usePathname } from "next/navigation";
import { ScrollArea } from "@/components/ui/scroll-area";
import { SidebarInset, SidebarProvider } from "@/components/ui/sidebar";
import { TooltipProvider } from "@/components/ui/tooltip";
import { useSidebarStore } from "@/features/dashboard/lib/sidebar.store";
import { DashboardSidebar } from "./DashboardSidebar";
import { DashboardTopbar } from "./DashboardTopbar";

/** Routes that need full-bleed layout (no padding, no max-width, no scroll wrapper) */
const FULL_BLEED_ROUTES = [
  "/dashboard/chatbot",
  "/dashboard/iocs",
  "/dashboard/document-builder",
];

export function DashboardShell({ children }: { children: React.ReactNode }) {
  const isCollapsed = useSidebarStore((state) => state.isCollapsed);
  const setCollapsed = useSidebarStore((state) => state.setCollapsed);
  const pathname = usePathname();
  const isFullBleed = FULL_BLEED_ROUTES.some((r) => pathname.startsWith(r));
  const isThreatsRoute = pathname.startsWith("/dashboard/threats");

  return (
    <TooltipProvider>
      <SidebarProvider
        open={!isCollapsed}
        onOpenChange={(open) => setCollapsed(!open)}
        style={
          {
            "--sidebar-width": "16rem",
            "--sidebar-width-icon": "4rem",
          } as React.CSSProperties
        }
      >
        <DashboardSidebar />

        <SidebarInset className="h-svh overflow-hidden bg-background">
          <DashboardTopbar />

          {isFullBleed ? (
            <div className="h-[calc(100svh-3.5rem)] overflow-hidden">
              <div className="h-full">{children}</div>
            </div>
          ) : (
            <ScrollArea className="h-[calc(100svh-3.5rem)]">
              <main
                className={`mx-auto w-full p-4 sm:p-6 lg:p-8 ${
                  isThreatsRoute ? "max-w-420" : "max-w-300"
                }`}
              >
                {children}
              </main>
            </ScrollArea>
          )}
        </SidebarInset>
      </SidebarProvider>
    </TooltipProvider>
  );
}
