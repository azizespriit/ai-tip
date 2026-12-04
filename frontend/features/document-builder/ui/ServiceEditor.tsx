"use client";

import * as React from "react";
import { Plus, Trash2 } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

interface ServiceRow {
  name: string;
  port: number | string;
  protocol: string;
}

interface ServiceEditorProps {
  value: any;
  onChange: (value: ServiceRow[]) => void;
}

const PROTOCOLS = [
  { label: "TCP", value: "TCP" },
  { label: "UDP", value: "UDP" },
  { label: "TLS", value: "TLS" },
  { label: "HTTP", value: "HTTP" },
  { label: "HTTPS", value: "HTTPS" },
];

const EMPTY_ROW: ServiceRow = { name: "", port: "", protocol: "TCP" };

export function ServiceEditor({ value, onChange }: ServiceEditorProps) {
  const services: ServiceRow[] = Array.isArray(value) ? value : [{ ...EMPTY_ROW }];

  function updateRow(index: number, field: keyof ServiceRow, v: string) {
    const next = services.map((row, i) =>
      i === index ? { ...row, [field]: field === "port" ? v : v } : row,
    );
    onChange(next);
  }

  function addRow() {
    onChange([...services, { ...EMPTY_ROW }]);
  }

  function removeRow(index: number) {
    const next = services.filter((_, i) => i !== index);
    onChange(next.length > 0 ? next : [{ ...EMPTY_ROW }]);
  }

  return (
    <div className="space-y-3">
      {services.map((row, index) => (
        <div
          key={index}
          className="grid grid-cols-[1fr_80px_100px_auto] items-end gap-2 rounded-lg border border-border bg-muted/30 p-3 dark:bg-muted/10"
        >
          <div className="space-y-1.5">
            <Label htmlFor={`svc-name-${index}`}>Name</Label>
            <Input
              id={`svc-name-${index}`}
              value={row.name}
              onChange={(e) => updateRow(index, "name", e.target.value)}
              placeholder="e.g., HTTPS"
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor={`svc-port-${index}`}>Port</Label>
            <Input
              id={`svc-port-${index}`}
              type="number"
              value={row.port}
              onChange={(e) => updateRow(index, "port", e.target.value)}
              placeholder="443"
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor={`svc-proto-${index}`}>Protocol</Label>
            <Select
              value={row.protocol}
              onValueChange={(v) => updateRow(index, "protocol", v)}
            >
              <SelectTrigger id={`svc-proto-${index}`} className="w-full">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {PROTOCOLS.map((p) => (
                  <SelectItem key={p.value} value={p.value}>
                    {p.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <Button
            type="button"
            variant="ghost"
            size="icon-sm"
            onClick={() => removeRow(index)}
            className="text-muted-foreground hover:text-destructive"
          >
            <Trash2 className="size-3.5" />
          </Button>
        </div>
      ))}
      <Button
        type="button"
        variant="outline"
        size="sm"
        onClick={addRow}
        className="w-full"
      >
        <Plus className="size-3.5" />
        Add service
      </Button>
    </div>
  );
}
