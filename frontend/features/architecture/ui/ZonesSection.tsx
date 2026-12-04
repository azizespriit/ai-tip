"use client";

import { Network, Server, Shield, Layers } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import type { ZoneWithAssets } from "../types";

const ZONE_ICON: Record<string, React.ElementType> = {
  dmz: Shield,
  internal: Server,
  cloud: Layers,
  iot: Network,
  scada: Network,
};

const ZONE_COLOR: Record<string, string> = {
  dmz: "border-l-orange-500",
  internal: "border-l-blue-500",
  cloud: "border-l-violet-500",
  iot: "border-l-emerald-500",
  scada: "border-l-red-500",
  other: "border-l-muted-foreground",
};

interface ZonesSectionProps {
  zones: ZoneWithAssets[];
}

export function ZonesSection({ zones }: ZonesSectionProps) {
  if (zones.length === 0) return null;

  return (
    <div className="space-y-3">
      <div>
        <h3 className="text-sm font-semibold">Detected Zones</h3>
        <p className="text-xs text-muted-foreground">
          Network zones identified in your architecture
        </p>
      </div>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {zones.map((zone) => {
          const Icon = ZONE_ICON[zone.zone_type.toLowerCase()] ?? Network;
          const borderColor =
            ZONE_COLOR[zone.zone_type.toLowerCase()] ?? ZONE_COLOR.other;

          return (
            <Card key={zone.id} className={`border-l-4 ${borderColor}`}>
              <CardHeader className="pb-2">
                <CardTitle className="flex items-center gap-2 text-sm">
                  <Icon className="h-4 w-4 text-muted-foreground" />
                  {zone.zone_name}
                </CardTitle>
                <CardDescription className="flex items-center gap-2">
                  <Badge variant="outline" className="text-xs">
                    {zone.zone_type}
                  </Badge>
                  <span className="text-xs">
                    {zone.assets.length} asset
                    {zone.assets.length !== 1 && "s"}
                  </span>
                </CardDescription>
              </CardHeader>
              {zone.description && (
                <CardContent className="pt-0">
                  <p className="line-clamp-2 text-xs text-muted-foreground">
                    {zone.description}
                  </p>
                </CardContent>
              )}
            </Card>
          );
        })}
      </div>
    </div>
  );
}
