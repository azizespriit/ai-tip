import { RoleGuard } from "@/features/auth/components/role-guard";

export default function IocLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <RoleGuard allowedRoles={["analyst", "admin"]}>{children}</RoleGuard>;
}
