"use client";

import { useEffect } from "react";
import Link from "next/link";
import { AlertTriangle, RefreshCw } from "lucide-react";

import { Button } from "@/components/ui/button";

export default function ThreatsError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    // Keep minimal logging to help runtime diagnostics in dev.
    console.error("Threats route runtime error", error);
  }, [error]);

  return (
    <div className="flex min-h-[50vh] flex-col items-center justify-center gap-4 text-center">
      <AlertTriangle className="size-10 text-destructive" />
      <h2 className="text-lg font-semibold">Threat page failed to render</h2>
      <p className="max-w-xl text-sm text-muted-foreground">
        Something went wrong while rendering this page. You can retry now or go
        back to the Threat Radar list.
      </p>
      <div className="flex items-center gap-2">
        <Button onClick={reset} className="gap-2">
          <RefreshCw className="size-4" />
          Retry
        </Button>
        <Button asChild variant="outline">
          <Link href="/dashboard/threats">Back to Threat Radar</Link>
        </Button>
      </div>
    </div>
  );
}
