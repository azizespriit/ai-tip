import { RoleGuard } from "@/features/auth/components/role-guard";

export default function AnalystDashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <RoleGuard allowedRoles={["analyst"]}>{children}</RoleGuard>;
}

