"use client";

import * as React from "react";
import { Search } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Separator } from "@/components/ui/separator";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

import type { ZoneWithAssets } from "../types";

const CRITICALITY_VARIANT: Record<
  string,
  "default" | "secondary" | "destructive" | "outline"
> = {
  critical: "destructive",
  high: "default",
  medium: "secondary",
  low: "outline",
};

const PAGE_SIZE_OPTIONS = [10, 25, 50, 100] as const;

interface FlatAsset {
  id: string;
  asset_name: string;
  asset_type: string;
  vendor: string | null;
  product: string | null;
  version: string | null;
  criticality: string;
  zone_id: string;
  zone_name: string;
  zone_type: string;
}

interface AssetsTableProps {
  zones: ZoneWithAssets[];
}

export function AssetsTable({ zones }: AssetsTableProps) {
  const [search, setSearch] = React.useState("");
  const [zoneFilter, setZoneFilter] = React.useState("all");
  const [pageSize, setPageSize] = React.useState<string>("25");
  const [page, setPage] = React.useState(1);

  const deferredSearch = React.useDeferredValue(search);

  const flatAssets = React.useMemo<FlatAsset[]>(() => {
    const rows: FlatAsset[] = [];

    for (const zone of zones) {
      for (const asset of zone.assets) {
        rows.push({
          ...asset,
          zone_id: zone.id,
          zone_name: zone.zone_name,
          zone_type: zone.zone_type,
        });
      }
    }

    return rows;
  }, [zones]);

  const normalizedQuery = deferredSearch.trim().toLowerCase();

  const filteredAssets = React.useMemo(() => {
    return flatAssets.filter((asset) => {
      const inSelectedZone =
        zoneFilter === "all" || asset.zone_id === zoneFilter;
      if (!inSelectedZone) return false;

      if (!normalizedQuery) return true;

      return (
        asset.asset_name.toLowerCase().includes(normalizedQuery) ||
        asset.asset_type.toLowerCase().includes(normalizedQuery) ||
        asset.zone_name.toLowerCase().includes(normalizedQuery) ||
        (asset.vendor && asset.vendor.toLowerCase().includes(normalizedQuery)) ||
        (asset.product && asset.product.toLowerCase().includes(normalizedQuery)) ||
        (asset.version && asset.version.toLowerCase().includes(normalizedQuery))
      );
    });
  }, [flatAssets, normalizedQuery, zoneFilter]);

  const parsedPageSize = Number(pageSize);
  const totalPages = Math.max(1, Math.ceil(filteredAssets.length / parsedPageSize));

  React.useEffect(() => {
    setPage(1);
  }, [normalizedQuery, zoneFilter, pageSize]);

  React.useEffect(() => {
    if (zoneFilter === "all") return;
    const stillExists = zones.some((zone) => zone.id === zoneFilter);
    if (!stillExists) {
      setZoneFilter("all");
    }
  }, [zoneFilter, zones]);

  React.useEffect(() => {
    if (page > totalPages) {
      setPage(totalPages);
    }
  }, [page, totalPages]);

  if (flatAssets.length === 0) return null;

  const startIndex = (page - 1) * parsedPageSize;
  const endIndex = Math.min(startIndex + parsedPageSize, filteredAssets.length);
  const pageItems = filteredAssets.slice(startIndex, endIndex);

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-sm font-semibold">Assets</CardTitle>
        <CardDescription>
          {flatAssets.length} asset{flatAssets.length !== 1 && "s"} across {zones.length}{" "}
          zone{zones.length !== 1 && "s"}
        </CardDescription>
      </CardHeader>

      <CardContent className="space-y-4">
        <div className="grid gap-3 lg:grid-cols-[1fr_auto_auto]">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <Input
              aria-label="Search assets"
              placeholder="Search by asset, vendor, product, zone, or version"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              className="pl-9"
            />
          </div>

          <Select value={zoneFilter} onValueChange={setZoneFilter}>
            <SelectTrigger className="w-full lg:w-56" aria-label="Filter by zone">
              <SelectValue placeholder="All zones" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All zones</SelectItem>
              {zones.map((zone) => (
                <SelectItem key={zone.id} value={zone.id}>
                  {zone.zone_name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>

          <Select value={pageSize} onValueChange={setPageSize}>
            <SelectTrigger className="w-full lg:w-40" aria-label="Rows per page">
              <SelectValue placeholder="Rows per page" />
            </SelectTrigger>
            <SelectContent>
              {PAGE_SIZE_OPTIONS.map((option) => (
                <SelectItem key={option} value={String(option)}>
                  {option} rows
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <Separator />

        {pageItems.length === 0 ? (
          <div className="rounded-md border border-dashed p-8 text-center text-sm text-muted-foreground">
            {normalizedQuery || zoneFilter !== "all"
              ? "No assets match the current filters."
              : "No assets detected."}
          </div>
        ) : (
          <>
            <div className="md:hidden">
              <div className="space-y-2">
                {pageItems.map((asset) => (
                  <div key={asset.id} className="rounded-lg border bg-card p-3">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="text-sm font-medium">{asset.asset_name}</p>
                        <p className="text-xs text-muted-foreground">
                          {asset.asset_type} in {asset.zone_name}
                        </p>
                      </div>
                      <Badge
                        variant={
                          CRITICALITY_VARIANT[asset.criticality.toLowerCase()] ??
                          "outline"
                        }
                        className="capitalize"
                      >
                        {asset.criticality}
                      </Badge>
                    </div>

                    <div className="mt-3 grid grid-cols-2 gap-x-3 gap-y-1 text-xs text-muted-foreground">
                      <span>Vendor: {asset.vendor ?? "-"}</span>
                      <span>Product: {asset.product ?? "-"}</span>
                      <span>Version: {asset.version ?? "-"}</span>
                      <span>Zone type: {asset.zone_type}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="hidden md:block">
              <ScrollArea className="w-full rounded-md border">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Name</TableHead>
                      <TableHead>Type</TableHead>
                      <TableHead>Zone</TableHead>
                      <TableHead>Vendor</TableHead>
                      <TableHead>Product</TableHead>
                      <TableHead>Version</TableHead>
                      <TableHead>Criticality</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {pageItems.map((asset) => (
                      <TableRow key={asset.id}>
                        <TableCell className="font-medium">{asset.asset_name}</TableCell>
                        <TableCell>
                          <Badge variant="outline" className="text-xs">
                            {asset.asset_type}
                          </Badge>
                        </TableCell>
                        <TableCell className="text-muted-foreground">
                          {asset.zone_name}
                        </TableCell>
                        <TableCell>{asset.vendor ?? "-"}</TableCell>
                        <TableCell>{asset.product ?? "-"}</TableCell>
                        <TableCell>{asset.version ?? "-"}</TableCell>
                        <TableCell>
                          <Badge
                            variant={
                              CRITICALITY_VARIANT[asset.criticality.toLowerCase()] ??
                              "outline"
                            }
                            className="capitalize"
                          >
                            {asset.criticality}
                          </Badge>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </ScrollArea>
            </div>
          </>
        )}

        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <p aria-live="polite" className="text-xs text-muted-foreground">
            Showing {filteredAssets.length === 0 ? 0 : startIndex + 1}-{endIndex} of{" "}
            {filteredAssets.length} filtered assets ({flatAssets.length} total)
          </p>

          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setPage((current) => Math.max(1, current - 1))}
              disabled={page <= 1}
            >
              Previous
            </Button>
            <span className="min-w-24 text-center text-xs text-muted-foreground">
              Page {page} of {totalPages}
            </span>
            <Button
              variant="outline"
              size="sm"
              onClick={() =>
                setPage((current) => Math.min(totalPages, current + 1))
              }
              disabled={page >= totalPages}
            >
              Next
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
