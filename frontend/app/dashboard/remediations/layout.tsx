import { RoleGuard } from "@/features/auth/components/role-guard";

export default function RemediationsLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <RoleGuard allowedRoles={["analyst", "admin"]}>{children}</RoleGuard>;
}
