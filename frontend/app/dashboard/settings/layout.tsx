import { RoleGuard } from "@/features/auth/components/role-guard";

export default function SettingsLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <RoleGuard allowedRoles={["admin"]}>{children}</RoleGuard>;
}
