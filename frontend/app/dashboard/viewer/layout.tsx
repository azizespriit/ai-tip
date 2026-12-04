import { RoleGuard } from "@/features/auth/components/role-guard";

export default function ViewerDashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <RoleGuard allowedRoles={["viewer"]}>{children}</RoleGuard>;
}

