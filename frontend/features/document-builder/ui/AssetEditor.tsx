"use client";

import * as React from "react";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

interface AssetEditorProps {
  value: any;
  onChange: (value: any) => void;
}

const ASSET_TYPES = [
  { label: "Server", value: "server" },
  { label: "Workstation", value: "workstation" },
  { label: "Network Device", value: "network_device" },
  { label: "Firewall", value: "firewall" },
  { label: "Database", value: "database" },
  { label: "IoT Device", value: "iot" },
  { label: "Virtual Machine", value: "vm" },
  { label: "Container", value: "container" },
  { label: "Cloud Service", value: "cloud_service" },
  { label: "Other", value: "other" },
];

const CRITICALITY_LEVELS = [
  { label: "Low", value: "low" },
  { label: "Medium", value: "medium" },
  { label: "High", value: "high" },
  { label: "Critical", value: "critical" },
];

export function AssetEditor({ value, onChange }: AssetEditorProps) {
  const asset = value ?? {
    asset_name: "",
    asset_type: "",
    vendor: "",
    product: "",
    version: "",
    cpe: "",
    criticality: "",
  };

  function update(field: string, v: string) {
    onChange({ ...asset, [field]: v });
  }

  return (
    <div className="grid gap-3 sm:grid-cols-2">
      <div className="space-y-1.5">
        <Label htmlFor="asset-name">Asset Name *</Label>
        <Input
          id="asset-name"
          value={asset.asset_name ?? ""}
          onChange={(e) => update("asset_name", e.target.value)}
          placeholder="e.g., web-server-01"
          required
        />
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="asset-type">Asset Type</Label>
        <Select
          value={asset.asset_type ?? ""}
          onValueChange={(v) => update("asset_type", v)}
        >
          <SelectTrigger id="asset-type" className="w-full">
            <SelectValue placeholder="Select type..." />
          </SelectTrigger>
          <SelectContent>
            {ASSET_TYPES.map((t) => (
              <SelectItem key={t.value} value={t.value}>
                {t.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="asset-vendor">Vendor</Label>
        <Input
          id="asset-vendor"
          value={asset.vendor ?? ""}
          onChange={(e) => update("vendor", e.target.value)}
          placeholder="e.g., Apache, Microsoft"
        />
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="asset-product">Product</Label>
        <Input
          id="asset-product"
          value={asset.product ?? ""}
          onChange={(e) => update("product", e.target.value)}
          placeholder="e.g., httpd, Windows Server"
        />
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="asset-version">Version</Label>
        <Input
          id="asset-version"
          value={asset.version ?? ""}
          onChange={(e) => update("version", e.target.value)}
          placeholder="e.g., 2.4.57"
        />
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="asset-criticality">Criticality</Label>
        <Select
          value={asset.criticality ?? ""}
          onValueChange={(v) => update("criticality", v)}
        >
          <SelectTrigger id="asset-criticality" className="w-full">
            <SelectValue placeholder="Select level..." />
          </SelectTrigger>
          <SelectContent>
            {CRITICALITY_LEVELS.map((l) => (
              <SelectItem key={l.value} value={l.value}>
                {l.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
    </div>
  );
}
