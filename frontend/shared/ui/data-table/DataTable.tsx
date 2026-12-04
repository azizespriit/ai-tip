"use client";

import * as React from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Checkbox } from "@/components/ui/checkbox";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { cn } from "@/lib/utils";
import { DataTablePagination } from "./DataTablePagination";

type ResponsiveBreakpoint = "sm" | "md" | "lg" | "xl";

const breakpointClassMap: Record<ResponsiveBreakpoint, string> = {
  sm: "max-sm:hidden",
  md: "max-md:hidden",
  lg: "max-lg:hidden",
  xl: "max-xl:hidden",
};

export interface DataTableColumn<T> {
  key: string;
  header: React.ReactNode;
  cell: (row: T) => React.ReactNode;
  hiddenBelow?: ResponsiveBreakpoint;
  className?: string;
  headerClassName?: string;
}

interface DataTableProps<T> {
  data: T[];
  columns: DataTableColumn<T>[];
  getRowId: (row: T) => string;
  emptyMessage?: string;
  emptyState?: React.ReactNode;
  isLoading?: boolean;
  initialPageSize?: number;
  pageSizeOptions?: number[];
  renderBulkActions?: (
    selectedRows: T[],
    clearSelection: () => void
  ) => React.ReactNode;
}

export function DataTable<T>({
  data,
  columns,
  getRowId,
  emptyMessage = "No records found.",
  emptyState,
  isLoading = false,
  initialPageSize = 10,
  pageSizeOptions = [5, 10, 25, 50, 100],
  renderBulkActions,
}: DataTableProps<T>) {
  const [page, setPage] = React.useState(1);
  const [pageSize, setPageSize] = React.useState(initialPageSize);
  const [selectedRowIds, setSelectedRowIds] = React.useState<Set<string>>(
    () => new Set()
  );

  const rowIdSet = React.useMemo(() => new Set(data.map(getRowId)), [data, getRowId]);

  React.useEffect(() => {
    setSelectedRowIds((previous) => {
      const next = new Set<string>();
      previous.forEach((id) => {
        if (rowIdSet.has(id)) next.add(id);
      });
      if (
        next.size === previous.size &&
        Array.from(previous).every((id) => next.has(id))
      ) {
        return previous;
      }
      return next;
    });
  }, [rowIdSet]);

  const totalItems = data.length;
  const totalPages = Math.max(1, Math.ceil(totalItems / pageSize));

  React.useEffect(() => {
    setPage((current) => Math.min(current, totalPages));
  }, [totalPages]);

  const paginatedRows = React.useMemo(() => {
    const startIndex = (page - 1) * pageSize;
    const endIndex = startIndex + pageSize;
    return data.slice(startIndex, endIndex);
  }, [data, page, pageSize]);

  const pageRowIds = React.useMemo(
    () => paginatedRows.map((row) => getRowId(row)),
    [getRowId, paginatedRows]
  );

  const areAllPageRowsSelected =
    pageRowIds.length > 0 && pageRowIds.every((id) => selectedRowIds.has(id));
  const areSomePageRowsSelected =
    !areAllPageRowsSelected && pageRowIds.some((id) => selectedRowIds.has(id));

  const selectedRows = React.useMemo(() => {
    return data.filter((row) => selectedRowIds.has(getRowId(row)));
  }, [data, getRowId, selectedRowIds]);

  const clearSelection = React.useCallback(() => {
    setSelectedRowIds(new Set());
  }, []);

  const toggleSelectAllOnPage = (checked: boolean | "indeterminate") => {
    setSelectedRowIds((previous) => {
      const next = new Set(previous);
      if (checked === true) {
        pageRowIds.forEach((id) => next.add(id));
      } else {
        pageRowIds.forEach((id) => next.delete(id));
      }
      return next;
    });
  };

  const toggleRowSelection = (rowId: string, checked: boolean | "indeterminate") => {
    setSelectedRowIds((previous) => {
      const next = new Set(previous);
      if (checked === true) {
        next.add(rowId);
      } else {
        next.delete(rowId);
      }
      return next;
    });
  };

  return (
    <Card className="overflow-hidden border border-border py-0 shadow-sm">
      <CardContent className="p-0">
        {selectedRows.length > 0 && (
          <div className="flex flex-col gap-2 border-b border-border/80 bg-muted/50 px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-xs text-foreground">
              {selectedRows.length} row{selectedRows.length > 1 ? "s" : ""} selected
            </p>
            <div className="flex items-center gap-2">
              {renderBulkActions?.(selectedRows, clearSelection)}
              <Button
                type="button"
                size="sm"
                variant="ghost"
                onClick={clearSelection}
                aria-label="Clear selected rows"
              >
                Clear
              </Button>
            </div>
          </div>
        )}

        <Table>
          <TableHeader>
            <TableRow className="border-b-2 border-border bg-table-header hover:bg-table-header">
              <TableHead className="w-10">
                <Checkbox
                  checked={
                    areAllPageRowsSelected
                      ? true
                      : areSomePageRowsSelected
                        ? "indeterminate"
                        : false
                  }
                  onCheckedChange={toggleSelectAllOnPage}
                  aria-label="Select all rows on this page"
                />
              </TableHead>

              {columns.map((column) => (
                <TableHead
                  key={column.key}
                  className={cn(
                    column.hiddenBelow ? breakpointClassMap[column.hiddenBelow] : "",
                    column.headerClassName
                  )}
                >
                  {column.header}
                </TableHead>
              ))}
            </TableRow>
          </TableHeader>

          <TableBody>
            {isLoading ? (
              <TableRow className="bg-table-row">
                <TableCell colSpan={columns.length + 1} className="py-8 text-center">
                  <span className="text-xs text-muted-foreground">Loading...</span>
                </TableCell>
              </TableRow>
            ) : paginatedRows.length === 0 ? (
              <TableRow className="bg-table-row">
                {emptyState ? (
                  <TableCell colSpan={columns.length + 1} className="p-0">
                    {emptyState}
                  </TableCell>
                ) : (
                  <TableCell colSpan={columns.length + 1} className="py-8 text-center">
                    <span className="text-xs text-muted-foreground">{emptyMessage}</span>
                  </TableCell>
                )}
              </TableRow>
            ) : (
              paginatedRows.map((row) => {
                const rowId = getRowId(row);
                const checked = selectedRowIds.has(rowId);

                return (
                  <TableRow
                    key={rowId}
                    data-state={checked ? "selected" : undefined}
                    className="bg-table-row even:bg-table-row-alt data-[state=selected]:bg-primary/10"
                  >
                    <TableCell>
                      <Checkbox
                        checked={checked}
                        onCheckedChange={(value) =>
                          toggleRowSelection(rowId, value)
                        }
                        aria-label={`Select row ${rowId}`}
                      />
                    </TableCell>

                    {columns.map((column) => (
                      <TableCell
                        key={`${rowId}-${column.key}`}
                        className={cn(
                          column.hiddenBelow
                            ? breakpointClassMap[column.hiddenBelow]
                            : "",
                          column.className
                        )}
                      >
                        {column.cell(row)}
                      </TableCell>
                    ))}
                  </TableRow>
                );
              })
            )}
          </TableBody>
        </Table>

        <DataTablePagination
          page={page}
          pageSize={pageSize}
          totalItems={totalItems}
          totalPages={totalPages}
          pageSizeOptions={pageSizeOptions}
          onPageChange={setPage}
          onPageSizeChange={(nextSize) => {
            setPageSize(nextSize);
            setPage(1);
          }}
        />
      </CardContent>
    </Card>
  );
}
