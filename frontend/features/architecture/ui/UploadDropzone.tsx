"use client";

import * as React from "react";
import { Upload, FileText, X, FileUp } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

const ACCEPTED_TYPES = [
  "application/pdf",
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  "text/plain",
];
const ACCEPTED_EXTENSIONS = ".pdf,.docx,.txt";
const MAX_SIZE_BYTES = 20 * 1024 * 1024; // 20 MB

interface UploadDropzoneProps {
  onFileAccepted: (file: File) => void;
  isUploading: boolean;
  /** Compact variant for re-upload inside existing view */
  compact?: boolean;
}

export function UploadDropzone({
  onFileAccepted,
  isUploading,
  compact = false,
}: UploadDropzoneProps) {
  const [dragActive, setDragActive] = React.useState(false);
  const [selectedFile, setSelectedFile] = React.useState<File | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const inputRef = React.useRef<HTMLInputElement>(null);

  function validate(file: File): string | null {
    if (
      !ACCEPTED_TYPES.includes(file.type) &&
      !file.name.match(/\.(pdf|docx|txt)$/i)
    ) {
      return "Only PDF, DOCX, and TXT files are supported.";
    }
    if (file.size > MAX_SIZE_BYTES) {
      return "File must be under 20 MB.";
    }
    return null;
  }

  function handleFile(file: File) {
    const err = validate(file);
    if (err) {
      setError(err);
      setSelectedFile(null);
      return;
    }
    setError(null);
    setSelectedFile(file);
  }

  function handleDrop(e: React.DragEvent) {
    e.preventDefault();
    setDragActive(false);
    const file = e.dataTransfer.files[0];
    if (file) handleFile(file);
  }

  function handleChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (file) handleFile(file);
    e.target.value = "";
  }

  function handleSubmit() {
    if (selectedFile) {
      onFileAccepted(selectedFile);
      setSelectedFile(null);
    }
  }

  function formatSize(bytes: number) {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  }

  if (compact) {
    return (
      <div className="space-y-3">
        <div
          role="button"
          aria-label="Upload architecture document"
          aria-disabled={isUploading}
          tabIndex={0}
          onClick={() => inputRef.current?.click()}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === " ") inputRef.current?.click();
          }}
          onDragOver={(e) => {
            e.preventDefault();
            setDragActive(true);
          }}
          onDragLeave={() => setDragActive(false)}
          onDrop={handleDrop}
          className={cn(
            "flex cursor-pointer items-center justify-center gap-2 rounded-lg border-2 border-dashed px-4 py-6 transition-colors",
            dragActive
              ? "border-primary bg-primary/5"
              : "border-muted-foreground/25 hover:border-primary/50",
            isUploading && "pointer-events-none opacity-50",
          )}
        >
          <FileUp className="h-5 w-5 text-muted-foreground" />
          <span className="text-sm text-muted-foreground">
            Drop a file or click to browse
          </span>
          <input
            ref={inputRef}
            type="file"
            accept={ACCEPTED_EXTENSIONS}
            className="hidden"
            onChange={handleChange}
            disabled={isUploading}
          />
        </div>

        {error && (
          <p className="text-center text-sm text-destructive" role="alert">
            {error}
          </p>
        )}

        {selectedFile && !error && (
          <>
            <SelectedFileRow
              file={selectedFile}
              formatSize={formatSize}
              onClear={() => setSelectedFile(null)}
            />
            <Button
              onClick={handleSubmit}
              disabled={isUploading}
              size="sm"
              className="w-full"
            >
              {isUploading ? "Uploading…" : "Upload & Analyze"}
            </Button>
          </>
        )}
      </div>
    );
  }

  return (
    <Card className="mx-auto w-full max-w-xl">
      <CardHeader className="text-center">
        <div className="mx-auto mb-2 flex h-12 w-12 items-center justify-center rounded-full bg-primary/10">
          <Upload className="h-6 w-6 text-primary" />
        </div>
        <CardTitle>Upload Architecture Document</CardTitle>
        <CardDescription>
          Upload your network architecture document to enable context-aware
          threat analysis and the AI chatbot.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div
          role="button"
          aria-label="Upload architecture document"
          aria-disabled={isUploading}
          tabIndex={0}
          onClick={() => inputRef.current?.click()}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === " ") inputRef.current?.click();
          }}
          onDragOver={(e) => {
            e.preventDefault();
            setDragActive(true);
          }}
          onDragLeave={() => setDragActive(false)}
          onDrop={handleDrop}
          className={cn(
            "flex cursor-pointer flex-col items-center justify-center gap-3 rounded-lg border-2 border-dashed p-10 transition-colors",
            dragActive
              ? "border-primary bg-primary/5"
              : "border-muted-foreground/25 hover:border-primary/50",
            isUploading && "pointer-events-none opacity-50",
          )}
        >
          <FileUp className="h-10 w-10 text-muted-foreground" />
          <div className="text-center">
            <p className="text-sm font-medium">
              Drag & drop your file here, or click to browse
            </p>
            <p className="mt-1 text-xs text-muted-foreground">
              PDF, DOCX, or TXT — max 20 MB
            </p>
          </div>
          <input
            ref={inputRef}
            type="file"
            accept={ACCEPTED_EXTENSIONS}
            className="hidden"
            onChange={handleChange}
            disabled={isUploading}
          />
        </div>

        {error && (
          <p className="text-center text-sm text-destructive" role="alert">
            {error}
          </p>
        )}

        {selectedFile && !error && (
          <>
            <SelectedFileRow
              file={selectedFile}
              formatSize={formatSize}
              onClear={() => setSelectedFile(null)}
            />
            <Button
              onClick={handleSubmit}
              disabled={isUploading}
              className="w-full"
            >
              {isUploading ? "Uploading…" : "Upload & Analyze"}
            </Button>
          </>
        )}

        <p className="text-center text-xs text-muted-foreground">
          Your document will be analyzed to extract network zones, assets, and
          services. This data powers the AI chatbot and threat scoring.
        </p>
      </CardContent>
    </Card>
  );
}

function SelectedFileRow({
  file,
  formatSize,
  onClear,
}: {
  file: File;
  formatSize: (bytes: number) => string;
  onClear: () => void;
}) {
  return (
    <div className="flex items-center gap-3 rounded-md border bg-muted/40 px-4 py-3">
      <FileText className="h-5 w-5 shrink-0 text-muted-foreground" />
      <div className="min-w-0 flex-1">
        <p className="truncate text-sm font-medium">{file.name}</p>
        <p className="text-xs text-muted-foreground">{formatSize(file.size)}</p>
      </div>
      <button
        type="button"
        onClick={onClear}
        aria-label="Remove selected file"
        className="text-muted-foreground hover:text-foreground"
      >
        <X className="h-4 w-4" />
      </button>
    </div>
  );
}
