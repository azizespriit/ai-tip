"use client";

import * as React from "react";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

interface FlowEditorProps {
  value: any;
  onChange: (value: any) => void;
}

const TRANSPORTS = [
  { label: "TCP", value: "TCP" },
  { label: "UDP", value: "UDP" },
  { label: "TLS", value: "TLS" },
  { label: "HTTPS", value: "HTTPS" },
];

export function FlowEditor({ value, onChange }: FlowEditorProps) {
  const flow = value ?? {
    source_ref: "",
    destination_ref: "",
    transport: "",
    port: "",
    description: "",
  };

  function update(field: string, v: string) {
    onChange({ ...flow, [field]: v });
  }

  return (
    <div className="grid gap-3 sm:grid-cols-2">
      <div className="space-y-1.5">
        <Label htmlFor="flow-source">Source *</Label>
        <Input
          id="flow-source"
          value={flow.source_ref ?? ""}
          onChange={(e) => update("source_ref", e.target.value)}
          placeholder="e.g., web-server-01"
          required
        />
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="flow-dest">Destination *</Label>
        <Input
          id="flow-dest"
          value={flow.destination_ref ?? ""}
          onChange={(e) => update("destination_ref", e.target.value)}
          placeholder="e.g., db-server-01"
          required
        />
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="flow-transport">Transport</Label>
        <Select
          value={flow.transport ?? ""}
          onValueChange={(v) => update("transport", v)}
        >
          <SelectTrigger id="flow-transport" className="w-full">
            <SelectValue placeholder="Select transport..." />
          </SelectTrigger>
          <SelectContent>
            {TRANSPORTS.map((t) => (
              <SelectItem key={t.value} value={t.value}>
                {t.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="flow-port">Port</Label>
        <Input
          id="flow-port"
          type="number"
          value={flow.port ?? ""}
          onChange={(e) => update("port", e.target.value)}
          placeholder="e.g., 5432"
        />
      </div>
      <div className="space-y-1.5 sm:col-span-2">
        <Label htmlFor="flow-desc">Description</Label>
        <Textarea
          id="flow-desc"
          value={flow.description ?? ""}
          onChange={(e) => update("description", e.target.value)}
          placeholder="Describe the data flow..."
          rows={2}
        />
      </div>
    </div>
  );
}
