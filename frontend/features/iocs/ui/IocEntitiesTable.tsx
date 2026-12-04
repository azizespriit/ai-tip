"use client";

import { Shield } from "lucide-react";

import type { ThreatEntity } from "../types";

interface IocEntitiesTableProps {
  items: ThreatEntity[];
  isLoading: boolean;
  isError: boolean;
  onResetFilters?: () => void;
}

export function IocEntitiesTable({
  items: _items,
  isLoading: _isLoading,
  isError: _isError,
  onResetFilters: _onResetFilters,
}: IocEntitiesTableProps) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 py-20 text-center">
      <div className="grid size-12 place-items-center rounded-xl bg-muted">
        <Shield className="size-6 text-muted-foreground" />
      </div>
      <div>
        <p className="text-sm font-medium">Coming Soon</p>
        <p className="text-xs text-muted-foreground">
          Threat entity extraction will be available in a future update.
        </p>
      </div>
    </div>
  );
}
