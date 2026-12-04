import type { UserRole } from "@/features/auth/types";

export function getRoleHomeRoute(role: UserRole): string {
  if (role === "admin") return "/dashboard/admin";
  if (role === "analyst") return "/dashboard/analyst";
  return "/dashboard/viewer";
}

export type SidebarModuleKey =
  | "dashboard"
  | "chatbot"
  | "architecture"
  | "document-builder"
  | "threats"
  | "iocs"
  | "remediations"
  | "tickets"
  | "settings"
  | "users"
  | "cti-admin"
  | "shuffle"
  | "profile";

export interface RoleSidebarLink {
  module: SidebarModuleKey;
  href: string;
  label: string;
  description: string;
}

const roleSidebarLinks: Record<UserRole, RoleSidebarLink[]> = {
  viewer: [
    {
      module: "dashboard",
      href: "/dashboard/viewer",
      label: "Dashboard",
      description: "Read-only monitoring overview.",
    },
    {
      module: "threats",
      href: "/dashboard/threats",
      label: "Threat Radar",
      description: "View threat summaries and article details.",
    },
    {
      module: "profile",
      href: "/dashboard/profile",
      label: "Profile",
      description: "Manage your account profile and password.",
    },
  ],
  analyst: [
    {
      module: "dashboard",
      href: "/dashboard/analyst",
      label: "Dashboard",
      description: "Operational analyst workspace overview.",
    },
    {
      module: "architecture",
      href: "/dashboard/architecture",
      label: "Architecture",
      description: "Upload and manage your network architecture.",
    },
    {
      module: "chatbot",
      href: "/dashboard/chatbot",
      label: "Chatbot",
      description: "Architecture-aware RAG assistant.",
    },
    {
      module: "threats",
      href: "/dashboard/threats",
      label: "Threat Radar",
      description: "Investigate CTI threats and enrichments.",
    },
    {
      module: "iocs",
      href: "/dashboard/iocs",
      label: "IOC Explorer",
      description: "Search and filter extracted indicators.",
    },
    {
      module: "remediations",
      href: "/dashboard/remediations",
      label: "Remediations",
      description: "Review AI-generated remediation guidance.",
    },
    {
      module: "shuffle",
      href: "/dashboard/shuffle",
      label: "Shuffle Integration",
      description: "Live Shuffle SOAR workflow events and alert data.",
    },
    {
      module: "profile",
      href: "/dashboard/profile",
      label: "Profile",
      description: "Manage your account profile and password.",
    },
  ],
  admin: [
    {
      module: "dashboard",
      href: "/dashboard/admin",
      label: "Dashboard",
      description: "Platform administration and governance.",
    },
    {
      module: "chatbot",
      href: "/dashboard/chatbot",
      label: "Chatbot",
      description: "Architecture-aware RAG assistant.",
    },
    {
      module: "architecture",
      href: "/dashboard/architecture",
      label: "Architecture",
      description: "Upload and manage your network architecture.",
    },
    {
      module: "threats",
      href: "/dashboard/threats",
      label: "Threat Radar",
      description: "Investigate CTI threats and enrichments.",
    },
    {
      module: "iocs",
      href: "/dashboard/iocs",
      label: "IOC Explorer",
      description: "Search and filter extracted indicators.",
    },
    {
      module: "remediations",
      href: "/dashboard/remediations",
      label: "Remediations",
      description: "Review AI-generated remediation guidance.",
    },
    {
      module: "shuffle",
      href: "/dashboard/shuffle",
      label: "Shuffle Integration",
      description: "Live Shuffle SOAR workflow events and alert data.",
    },
    {
      module: "settings",
      href: "/dashboard/settings",
      label: "Settings",
      description: "Manage platform settings and integrations.",
    },
    {
      module: "users",
      href: "/dashboard/admin/users",
      label: "Users",
      description: "Manage users, roles, and access.",
    },
    {
      module: "cti-admin",
      href: "/dashboard/admin/cti",
      label: "CTI Sources",
      description: "Manage RSS feeds and ingestion jobs.",
    },
    {
      module: "profile",
      href: "/dashboard/profile",
      label: "Profile",
      description: "Manage your account profile and password.",
    },
  ],
};

export function getRoleSidebarLinks(role: UserRole): RoleSidebarLink[] {
  return roleSidebarLinks[role];
}
