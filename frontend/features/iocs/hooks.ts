import * as React from "react";
import {
  useMutation,
  useQuery,
  useQueryClient,
  keepPreviousData,
} from "@tanstack/react-query";
import {
  exportIocsApi,
  listIocsApi,
  getIocApi,
  getIocStatsApi,
  listWhitelistedIocsApi,
  listEntitiesApi,
  whitelistIocApi,
  unwhitelistIocApi,
} from "./api";
import type { EntityFilters, IOCFilters } from "./types";

const IOCS_KEY = ["iocs"] as const;
const IOC_STATS_KEY = ["iocs", "stats"] as const;
const ENTITIES_KEY = ["iocs", "entities"] as const;
const IOC_WHITELIST_KEY = ["iocs", "whitelist"] as const;

export function useIocs(filters: IOCFilters = {}) {
  return useQuery({
    queryKey: [...IOCS_KEY, filters],
    queryFn: () => listIocsApi(filters),
    placeholderData: keepPreviousData,
    retry: false,
  });
}

export function useIocDetail(iocId: string | null) {
  return useQuery({
    queryKey: [...IOCS_KEY, iocId],
    queryFn: () => getIocApi(iocId!),
    enabled: !!iocId,
    retry: false,
  });
}

export function useIocStats(filters: IOCFilters = {}) {
  return useQuery({
    queryKey: [...IOC_STATS_KEY, filters],
    queryFn: () => getIocStatsApi(filters),
    placeholderData: keepPreviousData,
    retry: false,
  });
}

export function useIocExport(filters: IOCFilters = {}, enabled = false) {
  return useQuery({
    queryKey: [...IOCS_KEY, "export", filters],
    queryFn: () => exportIocsApi(filters),
    enabled,
    retry: false,
  });
}

export function useEntities(filters: EntityFilters = {}) {
  return useQuery({
    queryKey: [...ENTITIES_KEY, filters],
    queryFn: () => listEntitiesApi(filters),
    placeholderData: keepPreviousData,
    retry: false,
  });
}

export function useWhitelistedIocs(page = 1, pageSize = 20) {
  return useQuery({
    queryKey: [...IOC_WHITELIST_KEY, page, pageSize],
    queryFn: () => listWhitelistedIocsApi(page, pageSize),
    placeholderData: keepPreviousData,
    retry: false,
  });
}

export function useWhitelistIoc() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (iocId: string) => whitelistIocApi(iocId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: IOCS_KEY });
      qc.invalidateQueries({ queryKey: IOC_STATS_KEY });
      qc.invalidateQueries({ queryKey: IOC_WHITELIST_KEY });
    },
  });
}

export function useUnwhitelistIoc() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (iocId: string) => unwhitelistIocApi(iocId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: IOCS_KEY });
      qc.invalidateQueries({ queryKey: IOC_STATS_KEY });
      qc.invalidateQueries({ queryKey: IOC_WHITELIST_KEY });
    },
  });
}

// ── Keyboard navigation hook ────────────────────────────────

interface UseKeyboardNavOptions {
  itemCount: number;
  selectedIndex: number;
  onSelect: (index: number) => void;
  onOpen: (index: number) => void;
  onClose: () => void;
  isOpen: boolean;
  enabled?: boolean;
}

export function useKeyboardNav({
  itemCount,
  selectedIndex,
  onSelect,
  onOpen,
  onClose,
  isOpen,
  enabled = true,
}: UseKeyboardNavOptions) {
  React.useEffect(() => {
    if (!enabled) return;

    function handleKeyDown(e: KeyboardEvent) {
      const target = e.target as HTMLElement;
      if (
        target.tagName === "INPUT" ||
        target.tagName === "TEXTAREA" ||
        target.tagName === "SELECT" ||
        target.isContentEditable
      ) {
        if (e.key === "Escape") {
          (target as HTMLInputElement).blur();
          e.preventDefault();
        }
        return;
      }

      switch (e.key) {
        case "j":
        case "ArrowDown":
          e.preventDefault();
          if (itemCount > 0) {
            const next = Math.min(selectedIndex + 1, itemCount - 1);
            onSelect(next);
          }
          break;
        case "k":
        case "ArrowUp":
          e.preventDefault();
          if (itemCount > 0) {
            const prev = Math.max(selectedIndex - 1, 0);
            onSelect(prev);
          }
          break;
        case "Enter":
          e.preventDefault();
          if (selectedIndex >= 0 && selectedIndex < itemCount) {
            onOpen(selectedIndex);
          }
          break;
        case "Escape":
          e.preventDefault();
          if (isOpen) onClose();
          break;
        case "/":
          e.preventDefault();
          document
            .querySelector<HTMLInputElement>("[data-ioc-search]")
            ?.focus();
          break;
      }
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [enabled, itemCount, selectedIndex, onSelect, onOpen, onClose, isOpen]);
}

// ── Debounced value hook ────────────────────────────────────

export function useDebouncedValue<T>(value: T, delay: number): T {
  const [debounced, setDebounced] = React.useState(value);

  React.useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delay);
    return () => clearTimeout(timer);
  }, [value, delay]);

  return debounced;
}
