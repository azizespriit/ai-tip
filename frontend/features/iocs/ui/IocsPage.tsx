"use client";

import * as React from "react";
import { toast } from "sonner";
import { motion, AnimatePresence } from "motion/react";
import {
  pageVariants,
  pageTransition,
  slideInLeft,
  panelSlideRight,
  fadeIn,
  ease,
  easeSlow,
} from "@/lib/motion";

import {
  ResizableHandle,
  ResizablePanel,
  ResizablePanelGroup,
} from "@/components/ui/resizable";
import { Button } from "@/components/ui/button";
import { useAuthStore } from "@/features/auth/store";

import { exportIocsApi } from "../api";
import {
  useEntities,
  useIocs,
  useIocStats,
  useWhitelistIoc,
  useUnwhitelistIoc,
  useKeyboardNav,
  useDebouncedValue,
} from "../hooks";
import type {
  IOCFilters,
  IOCItem,
  IOCSortField,
  SortDirection,
} from "../types";
import { IocCommandBar } from "./IocCommandBar";
import { IocEntitiesTable } from "./IocEntitiesTable";
import { IocResultsTable, IocPagination } from "./IocResultsTable";
import { IocInvestigationPanel } from "./IocInvestigationPanel";

export function IocsPage() {
  // ── Filter state ────────────────────────────────────────
  const [searchInput, setSearchInput] = React.useState("");
  const [typeFilter, setTypeFilter] = React.useState("all");
  const [confidenceRange, setConfidenceRange] = React.useState<
    [number, number]
  >([0, 100]);
  const [maliciousOnly, setMaliciousOnly] = React.useState(false);
  const [includeWhitelisted, setIncludeWhitelisted] = React.useState(false);
  const [viewMode, setViewMode] = React.useState<"iocs" | "entities">("iocs");
  const [exportFormat, setExportFormat] = React.useState<"csv" | "json">("csv");
  const [sortBy, setSortBy] = React.useState<IOCSortField>("last_seen_at");
  const [sortOrder, setSortOrder] = React.useState<SortDirection>("desc");
  const [page, setPage] = React.useState(1);
  const [whitelistPendingId, setWhitelistPendingId] = React.useState<
    string | null
  >(null);

  const debouncedSearch = useDebouncedValue(searchInput, 300);

  const filters: IOCFilters = React.useMemo(
    () => ({
      page,
      page_size: 40,
      ioc_type: typeFilter !== "all" ? typeFilter : undefined,
      value_search: debouncedSearch || undefined,
      min_confidence: confidenceRange[0] / 100,
      max_confidence: confidenceRange[1] / 100,
      malicious_only: maliciousOnly || undefined,
      include_whitelisted: includeWhitelisted || undefined,
      sort_by: sortBy,
      sort_order: sortOrder,
    }),
    [
      page,
      typeFilter,
      debouncedSearch,
      confidenceRange,
      maliciousOnly,
      includeWhitelisted,
      sortBy,
      sortOrder,
    ],
  );

  // Reset page when filters change
  React.useEffect(() => {
    setPage(1);
  }, [typeFilter, debouncedSearch, maliciousOnly]);

  const { data, isLoading, isError, refetch } = useIocs(filters);
  const stats = useIocStats(filters);
  const entities = useEntities({ page, page_size: 40 });
  const whitelistIoc = useWhitelistIoc();
  const unwhitelistIoc = useUnwhitelistIoc();
  const userRole = useAuthStore((state) => state.user?.role);
  const canManageWhitelist = userRole === "admin" || userRole === "analyst";

  const filteredItems = React.useMemo(() => data?.items ?? [], [data]);

  // ── Selection state ───────────────────────────────────
  const [selectedIndex, setSelectedIndex] = React.useState(0);
  const [activeIoc, setActiveIoc] = React.useState<IOCItem | null>(null);
  const [panelOpen, setPanelOpen] = React.useState(false);

  // Reset selection when items change
  React.useEffect(() => {
    setSelectedIndex(0);
  }, [filteredItems.length]);

  const handleRowClick = React.useCallback(
    (index: number) => {
      setSelectedIndex(index);
      const ioc = filteredItems[index];
      if (ioc) {
        setActiveIoc(ioc);
        setPanelOpen(true);
      }
    },
    [filteredItems],
  );

  const handleOpen = React.useCallback(
    (index: number) => {
      const ioc = filteredItems[index];
      if (ioc) {
        setActiveIoc(ioc);
        setPanelOpen(true);
      }
    },
    [filteredItems],
  );

  const handleClose = React.useCallback(() => {
    setPanelOpen(false);
  }, []);

  const onSortChange = React.useCallback(
    (field: IOCSortField) => {
      if (sortBy === field) {
        setSortOrder((prev) => (prev === "asc" ? "desc" : "asc"));
        return;
      }
      setSortBy(field);
      setSortOrder("desc");
    },
    [sortBy],
  );

  const handleExport = React.useCallback(
    async (format: "csv" | "json") => {
      try {
        const rows = await exportIocsApi({
          ...filters,
          page: undefined,
          page_size: undefined,
        });
        if (!rows.length) {
          toast.info("No IOC rows available for export");
          return;
        }

        if (format === "json") {
          const json = JSON.stringify(rows, null, 2);
          const blob = new Blob([json], {
            type: "application/json;charset=utf-8;",
          });
          const url = URL.createObjectURL(blob);
          const a = document.createElement("a");
          a.href = url;
          a.download = `ioc-export-${new Date().toISOString().slice(0, 10)}.json`;
          a.click();
          URL.revokeObjectURL(url);
          toast.success(`Exported ${rows.length} IOC rows as JSON`);
          return;
        }

        const header = [
          "id",
          "article_id",
          "ioc_type",
          "value",
          "context",
          "extraction_method",
          "confidence",
          "first_seen_at",
          "last_seen_at",
        ];
        const escapeCell = (value: unknown) => {
          const text = value == null ? "" : String(value);
          return `"${text.replaceAll('"', '""')}"`;
        };

        const csv = [
          header.join(","),
          ...rows.map((r) =>
            [
              r.id,
              r.article_id,
              r.ioc_type,
              r.value,
              r.context,
              r.extraction_method,
              r.confidence,
              r.first_seen_at,
              r.last_seen_at,
            ]
              .map(escapeCell)
              .join(","),
          ),
        ].join("\n");

        const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `ioc-export-${new Date().toISOString().slice(0, 10)}.csv`;
        a.click();
        URL.revokeObjectURL(url);
        toast.success(`Exported ${rows.length} IOC rows as CSV`);
      } catch {
        toast.error("Failed to export IOC data");
      }
    },
    [filters],
  );

  const handleResetFilters = React.useCallback(() => {
    setSearchInput("");
    setTypeFilter("all");
    setConfidenceRange([0, 100]);
    setMaliciousOnly(false);
    setIncludeWhitelisted(false);
    setSortBy("last_seen_at");
    setSortOrder("desc");
    setPage(1);
  }, []);

  const handleWhitelistToggle = React.useCallback(
    async (ioc: IOCItem) => {
      if (!canManageWhitelist || whitelistPendingId) return;

      setWhitelistPendingId(ioc.id);
      try {
        if (ioc.is_whitelisted) {
          await unwhitelistIoc.mutateAsync(ioc.id);
          toast.success("IOC removed from whitelist");
          setActiveIoc((prev) =>
            prev && prev.id === ioc.id
              ? { ...prev, is_whitelisted: false }
              : prev,
          );
        } else {
          await whitelistIoc.mutateAsync(ioc.id);
          toast.success("IOC added to whitelist");
          setActiveIoc((prev) =>
            prev && prev.id === ioc.id
              ? { ...prev, is_whitelisted: true }
              : prev,
          );
        }
      } catch {
        toast.error("Failed to update IOC whitelist status");
      } finally {
        setWhitelistPendingId(null);
      }
    },
    [canManageWhitelist, unwhitelistIoc, whitelistIoc, whitelistPendingId],
  );

  // ── Keyboard nav ──────────────────────────────────────
  useKeyboardNav({
    itemCount: filteredItems.length,
    selectedIndex,
    onSelect: setSelectedIndex,
    onOpen: handleOpen,
    onClose: handleClose,
    isOpen: panelOpen,
  });

  return (
    <motion.div
      variants={pageVariants}
      initial="initial"
      animate="animate"
      exit="exit"
      transition={pageTransition}
      className="h-full overflow-auto"
    >
      <div className="mx-auto flex h-full w-full max-w-300 flex-col gap-6 p-4 sm:p-6 lg:p-8">
        <motion.div
          variants={slideInLeft}
          initial="initial"
          animate="animate"
          transition={easeSlow}
        >
          <h1 className="text-2xl font-bold tracking-tight">IOC Explorer</h1>
          <p className="text-sm text-muted-foreground">
            Investigate extracted indicators, manage whitelist status, and
            export filtered datasets.
          </p>
        </motion.div>

        <motion.div
          variants={fadeIn}
          initial="initial"
          animate="animate"
          transition={{ ...ease, delay: 0.08 }}
          className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-xl border border-border bg-card shadow-sm"
        >
          {/* Command Bar */}
          <IocCommandBar
            searchValue={searchInput}
            onSearchChange={setSearchInput}
            typeFilter={typeFilter}
            onTypeFilterChange={setTypeFilter}
            confidenceRange={confidenceRange}
            onConfidenceChange={setConfidenceRange}
            maliciousOnly={maliciousOnly}
            onMaliciousOnlyChange={setMaliciousOnly}
            includeWhitelisted={includeWhitelisted}
            onIncludeWhitelistedChange={setIncludeWhitelisted}
            totalCount={stats.data?.total ?? data?.total ?? 0}
            statsByType={stats.data?.by_type}
            isLoading={isLoading}
            onRefresh={() => refetch()}
            onExport={handleExport}
            exportFormat={exportFormat}
            onExportFormatChange={setExportFormat}
            exportDisabled={isLoading}
          />

          <div className="flex items-center gap-2 border-b border-border px-4 py-2">
            {(["iocs", "entities"] as const).map((mode) => (
              <motion.div key={mode} whileTap={{ scale: 0.95 }}>
                <Button
                  size="sm"
                  variant={viewMode === mode ? "default" : "outline"}
                  onClick={() => setViewMode(mode)}
                >
                  {mode === "iocs" ? "IOC Explorer" : "Entity Explorer"}
                </Button>
              </motion.div>
            ))}
          </div>

          {/* Split Panel Layout */}
          <div className="flex-1 overflow-hidden">
            {viewMode === "entities" ? (
              <div className="flex h-full flex-col">
                <div className="flex-1 overflow-auto">
                  <IocEntitiesTable
                    items={entities.data?.items ?? []}
                    isLoading={entities.isLoading}
                    isError={entities.isError}
                    onResetFilters={handleResetFilters}
                  />
                </div>
                {entities.data && (
                  <IocPagination
                    page={entities.data.page}
                    pages={entities.data.pages}
                    total={entities.data.total}
                    onPageChange={setPage}
                  />
                )}
              </div>
            ) : panelOpen ? (
              <ResizablePanelGroup orientation="horizontal">
                {/* Results Table */}
                <ResizablePanel defaultSize={55} minSize={35}>
                  <div className="flex h-full flex-col">
                    <div className="flex-1 overflow-auto">
                      <IocResultsTable
                        items={filteredItems}
                        isLoading={isLoading}
                        isError={isError}
                        selectedIndex={selectedIndex}
                        onRowClick={handleRowClick}
                        activeId={activeIoc?.id ?? null}
                        sortBy={sortBy}
                        sortOrder={sortOrder}
                        onSortChange={onSortChange}
                        canManageWhitelist={canManageWhitelist}
                        whitelistPendingId={whitelistPendingId}
                        onWhitelistToggle={handleWhitelistToggle}
                        onResetFilters={handleResetFilters}
                      />
                    </div>
                    {data && (
                      <IocPagination
                        page={data.page}
                        pages={data.pages}
                        total={data.total}
                        onPageChange={setPage}
                      />
                    )}
                  </div>
                </ResizablePanel>

                <ResizableHandle withHandle />

                {/* Investigation Panel */}
                <ResizablePanel defaultSize={45} minSize={30}>
                  <AnimatePresence mode="wait">
                    {panelOpen && (
                      <motion.div
                        key={activeIoc?.id ?? "panel"}
                        variants={panelSlideRight}
                        initial="initial"
                        animate="animate"
                        exit="exit"
                        className="h-full"
                      >
                        <IocInvestigationPanel
                          ioc={activeIoc}
                          isLoading={false}
                          onClose={handleClose}
                          canManageWhitelist={canManageWhitelist}
                          whitelistPending={whitelistPendingId === activeIoc?.id}
                          onWhitelistToggle={handleWhitelistToggle}
                        />
                      </motion.div>
                    )}
                  </AnimatePresence>
                </ResizablePanel>
              </ResizablePanelGroup>
            ) : (
              <div className="flex h-full flex-col">
                <div className="flex-1 overflow-auto">
                  <IocResultsTable
                    items={filteredItems}
                    isLoading={isLoading}
                    isError={isError}
                    selectedIndex={selectedIndex}
                    onRowClick={handleRowClick}
                    activeId={null}
                    sortBy={sortBy}
                    sortOrder={sortOrder}
                    onSortChange={onSortChange}
                    canManageWhitelist={canManageWhitelist}
                    whitelistPendingId={whitelistPendingId}
                    onWhitelistToggle={handleWhitelistToggle}
                    onResetFilters={handleResetFilters}
                  />
                </div>
                {data && (
                  <IocPagination
                    page={data.page}
                    pages={data.pages}
                    total={data.total}
                    onPageChange={setPage}
                  />
                )}
              </div>
            )}
          </div>
        </motion.div>
      </div>
    </motion.div>
  );
}
