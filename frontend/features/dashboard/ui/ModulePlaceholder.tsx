import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

interface ModulePlaceholderProps {
  title: string;
  description: string;
  route: string;
  status?: string;
  highlights?: string[];
}

export function ModulePlaceholder({
  title,
  description,
  route,
  status = "Planned module scaffold",
  highlights = [],
}: ModulePlaceholderProps) {
  return (
    <div className="mx-auto flex w-full max-w-[1200px] flex-col gap-4">
      <Card className="border border-border shadow-sm">
        <CardHeader className="border-b border-border/70">
          <div className="flex items-center justify-between gap-3">
            <div>
              <CardTitle className="text-lg">{title}</CardTitle>
              <CardDescription>{description}</CardDescription>
            </div>
            <Badge variant="secondary">{status}</Badge>
          </div>
        </CardHeader>
        <CardContent className="pt-4 text-xs text-muted-foreground">
          Route:
          <code className="ml-2 rounded bg-muted px-1.5 py-0.5 text-xs text-foreground">
            {route}
          </code>
        </CardContent>
      </Card>

      {highlights.length > 0 ? (
        <Card className="border border-border shadow-sm">
          <CardHeader className="border-b border-border/70 pb-3">
            <CardTitle className="text-sm">Documentation Scope</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 pt-3 text-xs text-muted-foreground">
            {highlights.map((item) => (
              <p key={item}>{item}</p>
            ))}
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}
