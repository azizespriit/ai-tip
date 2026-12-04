"use client";

import { AlertTriangle, RotateCcw } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import type { ArchitectureStatus } from "../types";

interface FailureStateProps {
  status: ArchitectureStatus;
  onRetry: () => void;
  onCancel: () => void;
}

export function FailureState({ status, onRetry, onCancel }: FailureStateProps) {
  return (
    <Card
      className="mx-auto w-full max-w-xl border-destructive/50"
      role="alert"
    >
      <CardHeader className="text-center">
        <div className="mx-auto mb-2 flex h-12 w-12 items-center justify-center rounded-full bg-destructive/10">
          <AlertTriangle className="h-6 w-6 text-destructive" />
        </div>
        <CardTitle>Processing Failed</CardTitle>
        <CardDescription>
          We couldn&apos;t process your architecture document. You can try
          uploading again.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {status.error_message && (
          <div className="rounded-md bg-destructive/5 px-4 py-3">
            <p className="text-sm text-destructive">{status.error_message}</p>
          </div>
        )}
        <div className="text-center text-xs text-muted-foreground">
          File: {status.original_filename}
        </div>
        <div className="space-y-2">
          <Button onClick={onRetry} variant="outline" className="w-full">
            <RotateCcw className="mr-2 h-4 w-4" />
            Try Again
          </Button>
          <Button onClick={onCancel} variant="ghost" className="w-full">
            Annuler
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
