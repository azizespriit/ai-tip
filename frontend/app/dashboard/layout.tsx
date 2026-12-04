import { AuthGuard } from "@/features/auth/components/auth-guard";
import { DashboardShell } from "@/features/dashboard/ui/DashboardShell";

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <AuthGuard>
      <DashboardShell>{children}</DashboardShell>
    </AuthGuard>
  );
}

