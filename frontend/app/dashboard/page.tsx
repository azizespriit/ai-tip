"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import { Spinner } from "@/components/ui/spinner";
import { useAuthStore } from "@/features/auth/store";
import { getRoleHomeRoute } from "@/features/dashboard/lib/role-routes";

export default function DashboardPage() {
  const router = useRouter();
  const { user, isHydrated } = useAuthStore();

  React.useEffect(() => {
    if (!isHydrated || !user) return;
    router.replace(getRoleHomeRoute(user.role));
  }, [isHydrated, router, user]);

  return (
    <div className="flex h-[calc(100svh-3rem)] items-center justify-center">
      <Spinner className="size-6 text-muted-foreground" />
    </div>
  );
}
