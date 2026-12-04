"use client";

import * as React from "react";
import { FileText, Trash2 } from "lucide-react";
import { toast } from "sonner";

import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { useDeleteArchitecture } from "../hooks";
import type { FullArchitecture } from "../types";

const criticalityColor: Record<string, string> = {
  critical: "text-red-600 dark:text-red-400",
  high: "text-orange-600 dark:text-orange-400",
  medium: "text-yellow-600 dark:text-yellow-400",
  low: "text-green-600 dark:text-green-400",
};

interface ArchitectureProfileViewProps {
  data: FullArchitecture;
}

export function ArchitectureProfileView({ data }: ArchitectureProfileViewProps) {
  const { document, profile, zones } = data;
  const deleteMutation = useDeleteArchitecture();

  function handleDelete() {
    deleteMutation.mutate(undefined, {
      onSuccess: () => toast.success("Architecture deleted."),
      onError: () => toast.error("Failed to delete architecture."),
    });
  }

  const totalAssets = zones.reduce((sum, z) => sum + z.assets.length, 0);

  return (
    <div className="space-y-6">
      {/* Header card */}
      <Card>
        <CardHeader className="flex flex-row items-start justify-between gap-4">
          <div className="space-y-1">
            <CardTitle className="flex items-center gap-2 text-lg">
              <FileText className="h-5 w-5 text-primary" />
              {document.original_filename}
            </CardTitle>
            <CardDescription>
              {zones.length} zone{zones.length !== 1 && "s"} · {totalAssets}{" "}
              asset{totalAssets !== 1 && "s"}
              {document.profile_confidence != null && (
                <> · confidence {(document.profile_confidence * 100).toFixed(0)}%</>
              )}
            </CardDescription>
          </div>
          <AlertDialog>
            <AlertDialogTrigger asChild>
              <Button variant="destructive" size="sm">
                <Trash2 className="mr-1.5 h-4 w-4" />
                Delete
              </Button>
            </AlertDialogTrigger>
            <AlertDialogContent>
              <AlertDialogHeader>
                <AlertDialogTitle>Delete architecture?</AlertDialogTitle>
                <AlertDialogDescription>
                  This will permanently remove the document, extracted profile,
                  and all associated chunks. This action cannot be undone.
                </AlertDialogDescription>
              </AlertDialogHeader>
              <AlertDialogFooter>
                <AlertDialogCancel>Cancel</AlertDialogCancel>
                <AlertDialogAction
                  onClick={handleDelete}
                  disabled={deleteMutation.isPending}
                >
                  {deleteMutation.isPending ? "Deleting…" : "Delete"}
                </AlertDialogAction>
              </AlertDialogFooter>
            </AlertDialogContent>
          </AlertDialog>
        </CardHeader>
      </Card>

      {/* Zones accordion */}
      {zones.length > 0 && (
        <Accordion type="multiple" defaultValue={zones.map((z) => z.id)}>
          {zones.map((zone) => (
            <AccordionItem key={zone.id} value={zone.id}>
              <AccordionTrigger className="px-4 hover:no-underline">
                <div className="flex items-center gap-2">
                  <span className="font-medium">{zone.zone_name}</span>
                  <Badge variant="outline" className="text-xs">
                    {zone.zone_type}
                  </Badge>
                  <span className="text-xs text-muted-foreground">
                    {zone.assets.length} asset{zone.assets.length !== 1 && "s"}
                  </span>
                </div>
              </AccordionTrigger>
              <AccordionContent className="px-4 pb-4">
                {zone.description && (
                  <p className="mb-3 text-sm text-muted-foreground">
                    {zone.description}
                  </p>
                )}
                {zone.assets.length > 0 ? (
                  <div className="overflow-x-auto rounded-md border">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead>Name</TableHead>
                          <TableHead>Type</TableHead>
                          <TableHead>Vendor</TableHead>
                          <TableHead>Product</TableHead>
                          <TableHead>Version</TableHead>
                          <TableHead>Criticality</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {zone.assets.map((asset) => (
                          <TableRow key={asset.id}>
                            <TableCell className="font-medium">
                              {asset.asset_name}
                            </TableCell>
                            <TableCell>{asset.asset_type}</TableCell>
                            <TableCell>{asset.vendor ?? "—"}</TableCell>
                            <TableCell>{asset.product ?? "—"}</TableCell>
                            <TableCell>{asset.version ?? "—"}</TableCell>
                            <TableCell>
                              <span
                                className={
                                  criticalityColor[asset.criticality.toLowerCase()] ?? ""
                                }
                              >
                                {asset.criticality}
                              </span>
                            </TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </div>
                ) : (
                  <p className="text-sm text-muted-foreground">No assets in this zone.</p>
                )}
              </AccordionContent>
            </AccordionItem>
          ))}
        </Accordion>
      )}

      {/* Raw profile JSON (collapsed by default) */}
      {profile && (
        <Accordion type="single" collapsible>
          <AccordionItem value="raw-profile">
            <AccordionTrigger className="px-4 hover:no-underline">
              <span className="text-sm text-muted-foreground">
                Raw profile JSON
              </span>
            </AccordionTrigger>
            <AccordionContent className="px-4 pb-4">
              <pre className="max-h-96 overflow-auto rounded-md bg-muted p-4 text-xs">
                {JSON.stringify(profile.profile_json, null, 2)}
              </pre>
            </AccordionContent>
          </AccordionItem>
        </Accordion>
      )}
    </div>
  );
}
