"use client";

import * as React from "react";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import { Check, X } from "lucide-react";
import { AssetEditor } from "./AssetEditor";
import { ServiceEditor } from "./ServiceEditor";
import { FlowEditor } from "./FlowEditor";
import { ReviewPanel } from "./ReviewPanel";
import type { QuestionSchema, PreviewSection } from "../types";

interface BuilderInputRendererProps {
  question: QuestionSchema;
  value: any;
  onChange: (value: any) => void;
  /** Only used when input_type is "review" */
  previewSections?: PreviewSection[];
  onFinalize?: () => void;
  isFinalizing?: boolean;
}

export function BuilderInputRenderer({
  question,
  value,
  onChange,
  previewSections,
  onFinalize,
  isFinalizing,
}: BuilderInputRendererProps) {
  switch (question.input_type) {
    case "text":
      return (
        <Input
          value={value ?? ""}
          onChange={(e) => onChange(e.target.value)}
          placeholder={
            typeof question.default_value === "string"
              ? question.default_value
              : "Type your answer..."
          }
          required={question.required}
        />
      );

    case "textarea":
      return (
        <Textarea
          value={value ?? ""}
          onChange={(e) => onChange(e.target.value)}
          placeholder={
            typeof question.default_value === "string"
              ? question.default_value
              : "Describe in detail..."
          }
          required={question.required}
          rows={4}
        />
      );

    case "yes_no":
      return (
        <div className="grid grid-cols-2 gap-3">
          <button
            type="button"
            onClick={() => onChange(true)}
            className={`flex flex-col items-center gap-2 rounded-lg border p-4 transition-colors ${
              value === true
                ? "border-primary bg-primary/5 dark:bg-primary/10"
                : "border-border hover:border-primary/50 hover:bg-muted"
            }`}
          >
            <Check
              className={`size-5 ${
                value === true
                  ? "text-primary"
                  : "text-muted-foreground"
              }`}
            />
            <span className="text-sm font-medium">Yes</span>
          </button>
          <button
            type="button"
            onClick={() => onChange(false)}
            className={`flex flex-col items-center gap-2 rounded-lg border p-4 transition-colors ${
              value === false
                ? "border-destructive bg-destructive/5 dark:bg-destructive/10"
                : "border-border hover:border-destructive/50 hover:bg-muted"
            }`}
          >
            <X
              className={`size-5 ${
                value === false
                  ? "text-destructive"
                  : "text-muted-foreground"
              }`}
            />
            <span className="text-sm font-medium">No</span>
          </button>
        </div>
      );

    case "select":
      return (
        <Select
          value={value ?? ""}
          onValueChange={(v) => onChange(v)}
        >
          <SelectTrigger className="w-full">
            <SelectValue placeholder="Select an option..." />
          </SelectTrigger>
          <SelectContent>
            {question.options?.map((opt) => (
              <SelectItem key={opt.value} value={opt.value}>
                {opt.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      );

    case "radio":
      return (
        <RadioGroup
          value={value ?? ""}
          onValueChange={(v) => onChange(v)}
        >
          {question.options?.map((opt) => (
            <div key={opt.value} className="flex items-center gap-2">
              <RadioGroupItem value={opt.value} id={opt.value} />
              <Label htmlFor={opt.value}>{opt.label}</Label>
            </div>
          ))}
        </RadioGroup>
      );

    case "zone_editor":
      return <ZoneEditor value={value} onChange={onChange} />;

    case "asset_editor":
      return <AssetEditor value={value} onChange={onChange} />;

    case "service_editor":
      return <ServiceEditor value={value} onChange={onChange} />;

    case "flow_editor":
      return <FlowEditor value={value} onChange={onChange} />;

    case "review":
      return (
        <ReviewPanel
          previewSections={previewSections ?? []}
          onFinalize={onFinalize ?? (() => {})}
          isFinalizing={isFinalizing ?? false}
          canFinalize={
            previewSections?.every((s) => s.complete) ?? false
          }
        />
      );

    default:
      return (
        <Input
          value={value ?? ""}
          onChange={(e) => onChange(e.target.value)}
          placeholder="Type your answer..."
        />
      );
  }
}

// ── Inline Zone Editor ──────────────────────────────────────────────────

interface ZoneEditorProps {
  value: any;
  onChange: (value: any) => void;
}

function ZoneEditor({ value, onChange }: ZoneEditorProps) {
  const zone = value ?? { name: "", type: "", description: "" };

  function update(field: string, v: string) {
    onChange({ ...zone, [field]: v });
  }

  return (
    <div className="grid gap-3 sm:grid-cols-2">
      <div className="space-y-1.5 sm:col-span-2">
        <Label htmlFor="zone-name">Zone Name</Label>
        <Input
          id="zone-name"
          value={zone.name ?? ""}
          onChange={(e) => update("name", e.target.value)}
          placeholder="e.g., DMZ, Internal LAN"
          required
        />
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="zone-type">Zone Type</Label>
        <Select
          value={zone.type ?? ""}
          onValueChange={(v) => update("type", v)}
        >
          <SelectTrigger id="zone-type" className="w-full">
            <SelectValue placeholder="Select type..." />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="dmz">DMZ</SelectItem>
            <SelectItem value="internal">Internal</SelectItem>
            <SelectItem value="external">External</SelectItem>
            <SelectItem value="management">Management</SelectItem>
            <SelectItem value="cloud">Cloud</SelectItem>
            <SelectItem value="ot">OT / Industrial</SelectItem>
          </SelectContent>
        </Select>
      </div>
      <div className="space-y-1.5 sm:col-span-2">
        <Label htmlFor="zone-desc">Description</Label>
        <Textarea
          id="zone-desc"
          value={zone.description ?? ""}
          onChange={(e) => update("description", e.target.value)}
          placeholder="Brief description of this zone..."
          rows={2}
        />
      </div>
    </div>
  );
}
