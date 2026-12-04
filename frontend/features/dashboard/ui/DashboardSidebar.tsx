"use client";

import * as React from "react";
import type { ComponentType } from "react";
import Link from "next/link";
import {
  Bot,
  Building2,
  ChevronRight,
  ClipboardList,
  FileText,
  Fingerprint,
  Home,
  PanelLeftClose,
  PanelLeftOpen,
  LogOut,
  Radar,
  Rss,
  Settings2,
  Target,
  UserRoundPen,
  UserCog,
  Workflow,
} from "lucide-react";
import { usePathname, useRouter } from "next/navigation";
import { toast } from "sonner";

import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarMenuSub,
  SidebarMenuSubButton,
  SidebarMenuSubItem,
  SidebarRail,
  SidebarSeparator,
  useSidebar,
} from "@/components/ui/sidebar";
import { useLogout } from "@/features/auth/hooks";
import { useAuthStore } from "@/features/auth/store";
import {
  getRoleHomeRoute,
  getRoleSidebarLinks,
  type RoleSidebarLink,
  type SidebarModuleKey,
} from "@/features/dashboard/lib/role-routes";

type NavItem = {
  module: SidebarModuleKey;
  href: string;
  label: string;
  description: string;
  icon: ComponentType<{ className?: string }>;
};

type NavTreeItem = NavItem & {
  children?: NavItem[];
};

type NavSection = {
  label: string;
  items: NavTreeItem[];
};

const navIconByModule: Record<
  SidebarModuleKey,
  ComponentType<{ className?: string }>
> = {
  dashboard: Home,
  chatbot: Bot,
  architecture: Building2,
  "document-builder": FileText,
  threats: Radar,
  iocs: Fingerprint,
  remediations: Target,
  tickets: ClipboardList,
  settings: Settings2,
  users: UserCog,
  "cti-admin": Rss,
  shuffle: Workflow,
  profile: UserRoundPen,
};

function isRouteActive(pathname: string, href: string): boolean {
  if (pathname === href) return true;
  return pathname.startsWith(`${href}/`);
}

function getInitials(fullName?: string, email?: string): string {
  if (fullName) {
    const parts = fullName
      .split(" ")
      .map((part) => part.trim())
      .filter(Boolean);
    if (parts.length >= 2) {
      return `${parts[0][0] ?? ""}${parts[1][0] ?? ""}`.toUpperCase();
    }
    return (parts[0]?.slice(0, 2) ?? "U").toUpperCase();
  }
  return (email?.slice(0, 2) ?? "U").toUpperCase();
}

const sidebarNavButtonClassName =
  "transition-colors duration-200 hover:bg-sidebar-accent hover:text-sidebar-accent-foreground data-[active=true]:bg-sidebar-accent data-[active=true]:text-sidebar-accent-foreground data-[active=true]:font-semibold focus-visible:ring-2 focus-visible:ring-sidebar-ring";

function pickModule(
  moduleMap: Map<SidebarModuleKey, NavItem>,
  module: SidebarModuleKey,
): NavItem | null {
  return moduleMap.get(module) ?? null;
}

function withChildren(
  moduleMap: Map<SidebarModuleKey, NavItem>,
  parentModule: SidebarModuleKey,
  childModules: SidebarModuleKey[],
): NavTreeItem | null {
  const parent = pickModule(moduleMap, parentModule);
  if (!parent) return null;

  const children = childModules
    .map((module) => pickModule(moduleMap, module))
    .filter((item): item is NavItem => item !== null);

  return children.length > 0 ? { ...parent, children } : parent;
}

function compactItems<T>(items: Array<T | null>): T[] {
  return items.filter((item): item is T => item !== null);
}

function buildSidebarSections(
  role: "viewer" | "analyst" | "admin",
  moduleMap: Map<SidebarModuleKey, NavItem>,
): NavSection[] {
  if (role === "viewer") {
    return [
      {
        label: "Workspace",
        items: compactItems([pickModule(moduleMap, "dashboard")]),
      },
      {
        label: "Threat Intel",
        items: compactItems([pickModule(moduleMap, "threats")]),
      },
      {
        label: "Account",
        items: compactItems([pickModule(moduleMap, "profile")]),
      },
    ];
  }

  if (role === "analyst") {
    return [
      {
        label: "Workspace",
        items: compactItems([
          pickModule(moduleMap, "dashboard"),
          withChildren(moduleMap, "architecture", [
            "document-builder",
            "chatbot",
          ]),
        ]),
      },
      {
        label: "Threat Intel",
        items: compactItems([
          withChildren(moduleMap, "threats", ["iocs", "tickets"]),
          pickModule(moduleMap, "remediations"),
        ]),
      },
      {
        label: "Integrations",
        items: compactItems([pickModule(moduleMap, "shuffle")]),
      },
      {
        label: "Account",
        items: compactItems([pickModule(moduleMap, "profile")]),
      },
    ];
  }

  return [
    {
      label: "Workspace",
      items: compactItems([
        pickModule(moduleMap, "dashboard"),
        withChildren(moduleMap, "architecture", [
          "document-builder",
          "chatbot",
        ]),
      ]),
    },
    {
      label: "Threat Intel",
      items: compactItems([
        withChildren(moduleMap, "threats", ["iocs", "tickets", "cti-admin"]),
        pickModule(moduleMap, "remediations"),
      ]),
    },
    {
      label: "Integrations",
      items: compactItems([pickModule(moduleMap, "shuffle")]),
    },
    {
      label: "Administration",
      items: compactItems([
        pickModule(moduleMap, "users"),
        pickModule(moduleMap, "settings"),
      ]),
    },
    {
      label: "Account",
      items: compactItems([pickModule(moduleMap, "profile")]),
    },
  ];
}

export function DashboardSidebar() {
  const pathname = usePathname();
  const router = useRouter();
  const { state, toggleSidebar } = useSidebar();
  const logout = useLogout();
  const user = useAuthStore((state) => state.user);

  const role = user?.role ?? "viewer";
  const homeRoute = getRoleHomeRoute(role);

  const linksByModule = React.useMemo(() => {
    const moduleMap = new Map<SidebarModuleKey, NavItem>();

    getRoleSidebarLinks(role).forEach((link: RoleSidebarLink) => {
      moduleMap.set(link.module, {
        ...link,
        icon: navIconByModule[link.module],
      });
    });

    return moduleMap;
  }, [role]);

  const navSections = React.useMemo(
    () =>
      buildSidebarSections(role, linksByModule).filter(
        (section) => section.items.length > 0,
      ),
    [role, linksByModule],
  );

  const handleLogout = async () => {
    try {
      await logout.mutateAsync();
      toast.success("Logged out", {
        description: "You have been signed out successfully.",
      });
      router.replace("/login");
    } catch {
      toast.error("Logout failed", { description: "Please try again." });
    }
  };

  return (
    <Sidebar
      collapsible="icon"
      className="border-r border-sidebar-border animate-fade-in-left motion-reduce:animate-none"
    >
      <SidebarHeader className="p-3 group-data-[collapsible=icon]:p-2">
        <div className="flex items-start justify-between gap-2 group-data-[collapsible=icon]:flex-col group-data-[collapsible=icon]:items-center group-data-[collapsible=icon]:justify-start group-data-[collapsible=icon]:gap-1.5">
          <SidebarMenu className="min-w-0 flex-1 group-data-[collapsible=icon]:w-auto group-data-[collapsible=icon]:flex-none">
            <SidebarMenuItem>
              <SidebarMenuButton
                asChild
                size="lg"
                tooltip={{
                  className: "max-w-56 py-2",
                  children: (
                    <div className="flex flex-col gap-0.5">
                      <span className="font-medium">PI NIDS 2026</span>
                      <span className="text-[11px] text-background/80">
                        Sidebar navigation and quick access.
                      </span>
                    </div>
                  ),
                }}
              >
                <Link href={homeRoute} aria-label="Go to dashboard home">
                  <div className="grid size-7 shrink-0 place-items-center rounded-md bg-sidebar-primary text-xs font-semibold text-sidebar-primary-foreground">
                    PN
                  </div>
                  <div className="grid flex-1 text-left text-xs">
                    <span className="truncate font-semibold">PI NIDS 2026</span>
                    <span className="truncate text-[11px] text-sidebar-foreground/70">
                      Navigation Console
                    </span>
                  </div>
                </Link>
              </SidebarMenuButton>
            </SidebarMenuItem>
          </SidebarMenu>

          <Button
            type="button"
            variant="ghost"
            size="icon-sm"
            onClick={toggleSidebar}
            aria-label={
              state === "expanded" ? "Collapse sidebar" : "Expand sidebar"
            }
            className="mt-0.5 shrink-0 rounded-full border border-sidebar-border/80 bg-sidebar-accent/15 text-sidebar-foreground hover:bg-sidebar-accent hover:text-sidebar-accent-foreground focus-visible:ring-2 focus-visible:ring-sidebar-ring group-data-[collapsible=icon]:mt-0"
          >
            {state === "expanded" ? (
              <PanelLeftClose className="size-3.5" />
            ) : (
              <PanelLeftOpen className="size-3.5" />
            )}
          </Button>
        </div>
      </SidebarHeader>

      <SidebarSeparator />

      <SidebarContent>
        {navSections.map((section) => (
          <SidebarGroup key={section.label}>
            <SidebarGroupLabel>{section.label}</SidebarGroupLabel>
            <SidebarGroupContent>
              <SidebarMenu role="list" aria-label={`${section.label} links`}>
                {section.items.map((item) => {
                  const isParentActive =
                    (item.href === homeRoute
                      ? pathname === item.href
                      : isRouteActive(pathname, item.href)) ||
                    Boolean(
                      item.children?.some((child) =>
                        isRouteActive(pathname, child.href),
                      ),
                    );

                  return (
                    <SidebarMenuItem key={item.href}>
                      <SidebarMenuButton
                        asChild
                        isActive={isParentActive}
                        tooltip={{
                          className: "max-w-60 py-2",
                          children: (
                            <div className="flex flex-col gap-0.5">
                              <span className="font-medium">{item.label}</span>
                              <span className="text-[11px] text-background/80">
                                {item.description}
                              </span>
                            </div>
                          ),
                        }}
                        className={sidebarNavButtonClassName}
                      >
                        <Link
                          href={item.href}
                          aria-current={isParentActive ? "page" : undefined}
                        >
                          <item.icon className="size-4" />
                          <span>{item.label}</span>
                          {item.children?.length ? (
                            <ChevronRight className="ml-auto size-3.5 text-sidebar-foreground/50" />
                          ) : null}
                        </Link>
                      </SidebarMenuButton>

                      {item.children?.length ? (
                        <SidebarMenuSub>
                          {item.children.map((child) => {
                            const isChildActive = isRouteActive(
                              pathname,
                              child.href,
                            );

                            return (
                              <SidebarMenuSubItem key={child.href}>
                                <SidebarMenuSubButton
                                  asChild
                                  isActive={isChildActive}
                                >
                                  <Link
                                    href={child.href}
                                    aria-current={
                                      isChildActive ? "page" : undefined
                                    }
                                  >
                                    <child.icon className="size-3.5" />
                                    <span>{child.label}</span>
                                  </Link>
                                </SidebarMenuSubButton>
                              </SidebarMenuSubItem>
                            );
                          })}
                        </SidebarMenuSub>
                      ) : null}
                    </SidebarMenuItem>
                  );
                })}
              </SidebarMenu>
            </SidebarGroupContent>
          </SidebarGroup>
        ))}
      </SidebarContent>

      <SidebarFooter>
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton
              size="lg"
              className="pointer-events-none opacity-100"
            >
              <Avatar size="sm">
                <AvatarFallback>
                  {getInitials(user?.full_name, user?.email)}
                </AvatarFallback>
              </Avatar>
              <div className="grid flex-1 text-left text-xs leading-tight">
                <span className="truncate font-medium">
                  {user?.full_name ?? "User"}
                </span>
                <span className="truncate text-[11px] text-sidebar-foreground/75">
                  {user?.email ?? "No email"}
                </span>
              </div>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>

        <SidebarSeparator />

        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton
              onClick={handleLogout}
              tooltip={{
                className: "py-2",
                children: (
                  <div className="flex flex-col gap-0.5">
                    <span className="font-medium">Logout</span>
                    <span className="text-[11px] text-background/80">
                      Sign out of your current session.
                    </span>
                  </div>
                ),
              }}
              className="text-destructive hover:bg-destructive/10 hover:text-destructive focus-visible:ring-destructive/30"
            >
              <LogOut className="size-4" />
              <span>{logout.isPending ? "Logging out..." : "Logout"}</span>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarFooter>

      <SidebarRail />
    </Sidebar>
  );
}
