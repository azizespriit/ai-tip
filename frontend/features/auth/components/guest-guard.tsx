"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import { useAuthStore } from "@/features/auth/store";
import { getAccessToken } from "@/features/auth/token-storage";

/**
 * Wraps auth pages (login, register).
 * Redirects to /dashboard if already authenticated.
 */
export function GuestGuard({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const { isAuthenticated } = useAuthStore();
  const [allowed, setAllowed] = React.useState(false);

  React.useEffect(() => {
    if (isAuthenticated || getAccessToken()) {
      router.replace("/dashboard");
    } else {
      setAllowed(true);
    }
  }, [isAuthenticated, router]);

  if (!allowed) return null;

  return <>{children}</>;
}
