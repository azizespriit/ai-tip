"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import { Spinner } from "@/components/ui/spinner";
import { getRoleHomeRoute } from "@/features/dashboard/lib/role-routes";
import { useAuthStore } from "@/features/auth/store";
import type { UserRole } from "@/features/auth/types";

interface RoleGuardProps {
  allowedRoles: UserRole[];
  children: React.ReactNode;
}

export function RoleGuard({ allowedRoles, children }: RoleGuardProps) {
  const router = useRouter();
  const { user, isHydrated } = useAuthStore();
  const [allowed, setAllowed] = React.useState(false);

  React.useEffect(() => {
    if (!isHydrated || !user) return;

    if (!allowedRoles.includes(user.role)) {
      router.replace(getRoleHomeRoute(user.role));
      return;
    }

    setAllowed(true);
  }, [allowedRoles, isHydrated, router, user]);

  if (!isHydrated || !user || !allowed) {
    return (
      <div className="flex h-[calc(100svh-3rem)] items-center justify-center">
        <Spinner className="size-6 text-muted-foreground" />
      </div>
    );
  }

  return <>{children}</>;
}

