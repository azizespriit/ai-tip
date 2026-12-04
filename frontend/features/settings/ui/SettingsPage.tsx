"use client";

import * as React from "react";
import { format } from "date-fns";
import {
  AlertTriangle,
  CheckCircle2,
  Loader2,
  Plug,
  Settings,
  Users,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

import { UserManagementPage } from "@/features/users";

import { useIntegrations } from "../hooks";

export function SettingsPage() {
  return (
    <div className="flex flex-col gap-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold tracking-tight">
          Settings & Integrations
        </h1>
        <p className="text-sm text-muted-foreground">
          Manage users, integrations, and platform configuration.
        </p>
      </div>

      <Tabs defaultValue="users" className="w-full">
        <TabsList>
          <TabsTrigger value="users" className="gap-1.5">
            <Users className="size-4" />
            Users
          </TabsTrigger>
          <TabsTrigger value="integrations" className="gap-1.5">
            <Plug className="size-4" />
            Integrations
          </TabsTrigger>
          <TabsTrigger value="platform" className="gap-1.5">
            <Settings className="size-4" />
            Platform
          </TabsTrigger>
        </TabsList>

        {/* Users Tab */}
        <TabsContent value="users" className="mt-4">
          <UserManagementPage />
        </TabsContent>

        {/* Integrations Tab */}
        <TabsContent value="integrations" className="mt-4">
          <IntegrationsPanel />
        </TabsContent>

        {/* Platform Tab */}
        <TabsContent value="platform" className="mt-4">
          <PlatformPanel />
        </TabsContent>
      </Tabs>
    </div>
  );
}

function IntegrationsPanel() {
  const { data, isLoading, isError } = useIntegrations();

  return (
    <div className="flex flex-col gap-4">
      <Card className="border border-border shadow-sm">
        <CardHeader className="border-b border-border/70">
          <div className="flex items-start justify-between">
            <div>
              <CardTitle className="text-sm">Trello Integration</CardTitle>
              <CardDescription>
                Connect a Trello board to synchronize incident-response tickets.
              </CardDescription>
            </div>
            <Button size="sm" variant="outline" disabled>
              Configure
            </Button>
          </div>
        </CardHeader>
        <CardContent className="pt-4">
          {isLoading ? (
            <div className="flex items-center justify-center p-8">
              <Loader2 className="size-5 animate-spin text-muted-foreground" />
            </div>
          ) : isError ? (
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <AlertTriangle className="size-4 text-destructive" />
              Integration endpoint not yet implemented.
            </div>
          ) : !data?.length ? (
            <p className="text-sm text-muted-foreground">
              No integrations configured. Connect your Trello account to get
              started.
            </p>
          ) : (
            <div className="space-y-3">
              {data.map((config) => (
                <div
                  key={config.id}
                  className="flex items-center justify-between rounded-md border border-border p-3"
                >
                  <div className="flex items-center gap-3">
                    <div className="rounded-md bg-blue-500/10 p-2 text-blue-500">
                      <Plug className="size-4" />
                    </div>
                    <div>
                      <p className="text-sm font-medium capitalize">
                        {config.provider}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        Board: {config.board_id ?? "—"} &middot; List:{" "}
                        {config.list_id ?? "—"}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge
                      variant="outline"
                      className={
                        config.is_active
                          ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-500"
                          : "border-muted bg-muted text-muted-foreground"
                      }
                    >
                      {config.is_active ? "Active" : "Inactive"}
                    </Badge>
                    {config.last_verified_at && (
                      <span className="text-xs text-muted-foreground">
                        Verified{" "}
                        {format(
                          new Date(config.last_verified_at),
                          "MMM d, yyyy",
                        )}
                      </span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function PlatformPanel() {
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <Card className="border border-border shadow-sm">
        <CardHeader className="border-b border-border/70 pb-3">
          <CardTitle className="text-sm">Pipeline Configuration</CardTitle>
          <CardDescription>
            CTI ingestion and scoring evaluation settings.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3 pt-4 text-sm text-muted-foreground">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="size-4 text-emerald-500" />
            CTI source ingestion — active
          </div>
          <div className="flex items-center gap-2">
            <CheckCircle2 className="size-4 text-emerald-500" />
            IOC extraction — active
          </div>
          <div className="flex items-center gap-2">
            <CheckCircle2 className="size-4 text-emerald-500" />
            Threat scoring — active
          </div>
          <p className="text-xs">
            Pipeline schedules are managed via backend workers.
          </p>
        </CardContent>
      </Card>

      <Card className="border border-border shadow-sm">
        <CardHeader className="border-b border-border/70 pb-3">
          <CardTitle className="text-sm">System Info</CardTitle>
          <CardDescription>
            Platform version and component status.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-2 pt-4 text-sm text-muted-foreground">
          <p>
            <span className="font-medium text-foreground">Version:</span> 1.0.0
          </p>
          <p>
            <span className="font-medium text-foreground">Backend:</span>{" "}
            FastAPI + PostgreSQL
          </p>
          <p>
            <span className="font-medium text-foreground">ML:</span> Ollama +
            SecureBERT NER
          </p>
          <p>
            <span className="font-medium text-foreground">Vector DB:</span>{" "}
            Qdrant
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
