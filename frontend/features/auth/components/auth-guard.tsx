"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { useAuthStore } from "@/features/auth/store";
import { fetchCurrentUser } from "@/features/auth/api";
import { AUTH_PROFILE_QUERY_KEY } from "@/features/auth/hooks";
import { getAccessToken, clearTokens } from "@/features/auth/token-storage";
import { Spinner } from "@/components/ui/spinner";

/**
 * Wraps pages that require authentication.
 * - If no token, redirects to /login.
 * - If token exists, fetches user and hydrates the store.
 * - Shows a spinner during loading.
 */
export function AuthGuard({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const queryClient = useQueryClient();
  const { isAuthenticated, isHydrated, setUser, clearUser, setHydrated } =
    useAuthStore();
  const [checking, setChecking] = React.useState(true);

  React.useEffect(() => {
    async function bootstrap() {
      const token = getAccessToken();
      if (!token) {
        clearUser();
        queryClient.clear();
        setHydrated();
        router.replace("/login");
        return;
      }

      try {
        const user = await fetchCurrentUser();
        setUser(user);
        queryClient.setQueryData(AUTH_PROFILE_QUERY_KEY, user);
      } catch {
        clearTokens();
        clearUser();
        queryClient.clear();
        router.replace("/login");
      } finally {
        setHydrated();
        setChecking(false);
      }
    }

    if (!isHydrated) {
      bootstrap();
    } else if (!isAuthenticated) {
      queryClient.clear();
      router.replace("/login");
    } else {
      setChecking(false);
    }
  }, [
    isHydrated,
    isAuthenticated,
    router,
    setUser,
    clearUser,
    setHydrated,
    queryClient,
  ]);

  if (checking || !isHydrated || !isAuthenticated) {
    return (
      <div className="flex h-screen items-center justify-center bg-background">
        <Spinner className="size-6 text-muted-foreground" />
      </div>
    );
  }

  return <>{children}</>;
}
