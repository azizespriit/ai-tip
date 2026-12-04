"use client";

import * as React from "react";
import {
  AlertTriangle,
  Clock3,
  Save,
  ShieldCheck,
  Trash2,
  UserCog,
} from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import type { UpdateManagedUserPayload } from "@/features/users/types";
import type { ManagedUser } from "@/features/users/types";

interface EditUserSheetProps {
  user: ManagedUser | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onDeactivate: (user: ManagedUser) => Promise<void>;
  onDelete: (user: ManagedUser) => Promise<void>;
  onSave: (user: ManagedUser, payload: UpdateManagedUserPayload) => Promise<void>;
  isDeactivating: boolean;
  isDeleting: boolean;
  isSaving: boolean;
  isCurrentUser: boolean;
}

function formatDateTime(value: string | null): string {
  if (!value) return "Never";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Invalid date";
  return new Intl.DateTimeFormat("en-US", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

export function EditUserSheet({
  user,
  open,
  onOpenChange,
  onDeactivate,
  onDelete,
  onSave,
  isDeactivating,
  isDeleting,
  isSaving,
  isCurrentUser,
}: EditUserSheetProps) {
  const [role, setRole] = React.useState<ManagedUser["role"]>("viewer");
  const [isActive, setIsActive] = React.useState(false);

  React.useEffect(() => {
    if (!user) return;
    setRole(user.role);
    setIsActive(user.is_active);
  }, [user]);

  if (!user) return null;

  const hasChanges = role !== user.role || isActive !== user.is_active;

  const roleLabel = user.role.charAt(0).toUpperCase() + user.role.slice(1);

  const handleSave = async () => {
    if (!hasChanges) {
      toast.info("No changes detected", {
        description: "Update at least one field before saving.",
      });
      return;
    }

    const payload: UpdateManagedUserPayload = {};
    if (role !== user.role) payload.role = role;
    if (isActive !== user.is_active) payload.is_active = isActive;

    try {
      await onSave(user, payload);
      onOpenChange(false);
    } catch {
      // Errors are surfaced by parent mutation handlers.
    }
  };

  const handleDelete = async () => {
    if (isCurrentUser) return;

    const confirmed = window.confirm(
      `Delete ${user.full_name}'s account permanently? This action cannot be undone.`
    );
    if (!confirmed) return;

    try {
      await onDelete(user);
      onOpenChange(false);
    } catch {
      // Errors are surfaced by parent mutation handlers.
    }
  };

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent
        className="w-full sm:max-w-xl overflow-y-auto p-0"
        aria-label="User management sheet"
      >
        <SheetHeader className="sr-only">
          <SheetTitle>Manage user account</SheetTitle>
          <SheetDescription>
            Review account details and perform admin actions.
          </SheetDescription>
        </SheetHeader>

        <div className="border-b border-border/70 bg-muted/30 px-6 py-5">
          <p className="text-xs text-muted-foreground">User Account</p>
          <h2 className="mt-1 text-lg font-semibold text-foreground">{user.full_name}</h2>
          <p className="truncate text-xs text-muted-foreground">{user.email}</p>

          <div className="mt-3 flex flex-wrap items-center gap-2">
            <Badge variant="secondary">{roleLabel}</Badge>
            <Badge variant={user.is_active ? "default" : "outline"}>
              {user.is_active ? "Active" : "Inactive"}
            </Badge>
          </div>
        </div>

        <div className="space-y-5 px-6 pb-24 pt-6">
          <Card className="border border-border shadow-sm">
            <CardHeader className="border-b border-border/70">
              <CardTitle className="text-sm">Access Profile</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4 pt-4">
              <div className="space-y-1.5">
                <Label htmlFor="manage-user-full-name">Full name</Label>
                <p className="text-xs text-muted-foreground">
                  Read-only in current backend auth API.
                </p>
                <Input
                  id="manage-user-full-name"
                  value={user.full_name}
                  readOnly
                  disabled
                />
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <div className="flex items-center gap-1.5">
                    <Label htmlFor="manage-user-role">Role</Label>
                    <Tooltip>
                      <TooltipTrigger asChild>
                        <button
                          type="button"
                          className="text-muted-foreground transition-colors hover:text-foreground"
                          aria-label="Role help"
                        >
                          <UserCog className="size-3.5" />
                        </button>
                      </TooltipTrigger>
                      <TooltipContent side="top">
                        Role controls route access and module permissions.
                      </TooltipContent>
                    </Tooltip>
                  </div>
                  <Select
                    value={role}
                    onValueChange={(value) => setRole(value as ManagedUser["role"])}
                    disabled={isCurrentUser}
                  >
                    <SelectTrigger id="manage-user-role">
                      <SelectValue placeholder="Select role" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="admin">Admin</SelectItem>
                      <SelectItem value="analyst">Analyst</SelectItem>
                      <SelectItem value="viewer">Viewer</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-1.5">
                  <div className="flex items-center gap-1.5">
                    <Label htmlFor="manage-user-status">Status</Label>
                    <Tooltip>
                      <TooltipTrigger asChild>
                        <button
                          type="button"
                          className="text-muted-foreground transition-colors hover:text-foreground"
                          aria-label="Status help"
                        >
                          <ShieldCheck className="size-3.5" />
                        </button>
                      </TooltipTrigger>
                      <TooltipContent side="top">
                        Inactive users are blocked from login and API access.
                      </TooltipContent>
                    </Tooltip>
                  </div>
                  <Select
                    value={isActive ? "active" : "inactive"}
                    onValueChange={(value) => setIsActive(value === "active")}
                    disabled={isCurrentUser}
                  >
                    <SelectTrigger id="manage-user-status">
                      <SelectValue placeholder="Select status" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="active">Active</SelectItem>
                      <SelectItem value="inactive">Inactive</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>

              {isCurrentUser && (
                <p className="text-xs text-muted-foreground">
                  Your own role and status are protected from this panel.
                </p>
              )}
            </CardContent>
          </Card>

          <Card className="border border-border shadow-sm">
            <CardHeader className="border-b border-border/70">
              <CardTitle className="text-sm">Audit Details</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 pt-4 text-xs">
              <div className="flex items-center justify-between gap-3">
                <span className="text-muted-foreground">User ID</span>
                <span className="font-mono text-[11px]">{user.id}</span>
              </div>
              <div className="flex items-center justify-between gap-3">
                <span className="text-muted-foreground">Created</span>
                <span>{formatDateTime(user.created_at)}</span>
              </div>
              <div className="flex items-center justify-between gap-3">
                <span className="text-muted-foreground">Last Login</span>
                <span>{formatDateTime(user.last_login_at)}</span>
              </div>
            </CardContent>
          </Card>

          <Card className="border border-border shadow-sm">
            <CardHeader className="border-b border-border/70">
              <CardTitle className="text-sm">Security Action</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 pt-4 text-xs text-muted-foreground">
              <p>
                Deactivation revokes access. Deletion permanently removes this account.
              </p>
              <div className="rounded-md border border-border/70 bg-muted/30 p-3">
                <div className="flex items-start gap-2">
                  <Clock3 className="mt-0.5 size-4 text-primary" />
                  <p>
                    Use status changes for routine account control. Use destructive actions
                    below only for security incidents or account cleanup.
                  </p>
                </div>
              </div>
              {isCurrentUser && (
                <p className="font-medium text-destructive">
                  You cannot deactivate or delete your own account.
                </p>
              )}
              <div className="flex flex-wrap items-center gap-2">
                <Button
                  type="button"
                  size="sm"
                  variant="destructive"
                  onClick={() => onDeactivate(user)}
                  disabled={isCurrentUser || !user.is_active || isDeactivating}
                  aria-label="Deactivate selected user"
                >
                  <AlertTriangle className="size-4" />
                  {isDeactivating ? "Processing..." : "Deactivate Immediately"}
                </Button>
                <Button
                  type="button"
                  size="sm"
                  variant="destructive"
                  onClick={handleDelete}
                  disabled={isCurrentUser || isDeleting}
                  aria-label="Delete selected user"
                >
                  <Trash2 className="size-4" />
                  {isDeleting ? "Deleting..." : "Delete User"}
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>

        <div className="sticky bottom-0 mt-auto border-t border-border bg-background/95 px-6 py-4 backdrop-blur supports-backdrop-filter:bg-background/80">
          <div className="flex items-center justify-end gap-2">
            <Button
              type="button"
              variant="ghost"
              onClick={() => onOpenChange(false)}
              aria-label="Close user sheet"
            >
              Cancel
            </Button>
            <Button
              type="button"
              onClick={handleSave}
              disabled={!hasChanges || isSaving}
              aria-label="Save user changes"
            >
              <Save className="size-4" />
              {isSaving ? "Saving..." : "Save Changes"}
            </Button>
          </div>
        </div>
      </SheetContent>
    </Sheet>
  );
}
