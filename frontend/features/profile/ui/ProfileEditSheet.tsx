"use client";

import * as React from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { Save, ShieldCheck, UserRoundCog } from "lucide-react";
import { toast } from "sonner";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import { Skeleton } from "@/components/ui/skeleton";
import { Spinner } from "@/components/ui/spinner";
import { ApiClientError } from "@/features/auth/api";
import { useProfile, useUpdateProfile } from "@/features/auth/hooks";
import {
  profileUpdateSchema,
  type ProfileUpdateFormValues,
} from "../schemas";

interface ProfileEditSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function ProfileEditSheet({ open, onOpenChange }: ProfileEditSheetProps) {
  const profileQuery = useProfile({ enabled: open });
  const updateProfileMutation = useUpdateProfile();

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isDirty },
  } = useForm<ProfileUpdateFormValues>({
    resolver: zodResolver(profileUpdateSchema),
    defaultValues: {
      full_name: "",
      current_password: "",
      new_password: "",
    },
    mode: "onTouched",
  });

  const profile = profileQuery.data;

  React.useEffect(() => {
    if (!profile) return;
    reset({
      full_name: profile.full_name,
      current_password: "",
      new_password: "",
    });
  }, [profile, reset]);

  const onSubmit = handleSubmit(async (values) => {
    if (!profile) return;

    const normalizedFullName = values.full_name.trim();
    const currentPassword = values.current_password?.trim() ?? "";
    const newPassword = values.new_password?.trim() ?? "";

    const payload: {
      full_name?: string;
      current_password?: string;
      new_password?: string;
    } = {};

    if (normalizedFullName !== profile.full_name) {
      payload.full_name = normalizedFullName;
    }

    if (currentPassword && newPassword) {
      payload.current_password = currentPassword;
      payload.new_password = newPassword;
    }

    if (Object.keys(payload).length === 0) {
      toast.info("No changes detected", {
        description: "Update at least one field before saving.",
      });
      return;
    }

    try {
      const updated = await updateProfileMutation.mutateAsync(payload);
      toast.success("Profile updated", {
        description: "Your profile changes were saved successfully.",
      });
      reset({
        full_name: updated.full_name,
        current_password: "",
        new_password: "",
      });
      onOpenChange(false);
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to update profile. Please try again.";
      toast.error("Profile update failed", { description: message });
    }
  });

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent
        className="w-full sm:max-w-xl overflow-y-auto p-0"
        aria-label="Edit profile sheet"
      >
        <SheetHeader className="sr-only">
          <SheetTitle>Edit profile</SheetTitle>
          <SheetDescription>
            Update your account details and security settings.
          </SheetDescription>
        </SheetHeader>

        <div className="border-b border-border/70 bg-muted/30 px-6 py-5">
          <Badge variant="secondary" className="gap-1">
            <UserRoundCog className="size-3.5" />
            Profile Settings
          </Badge>
        </div>

        <div className="space-y-5 px-6 pb-24 pt-5">
          {profileQuery.isLoading ? (
            <Card className="border border-border">
              <CardHeader>
                <CardTitle>
                  <Skeleton className="h-5 w-40" />
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <Skeleton className="h-10 w-full" />
                <Skeleton className="h-10 w-full" />
                <Skeleton className="h-10 w-full" />
              </CardContent>
            </Card>
          ) : profileQuery.isError || !profile ? (
            <Alert variant="destructive">
              <AlertTitle>Unable to load profile</AlertTitle>
              <AlertDescription>
                Please retry in a moment to continue editing your profile.
              </AlertDescription>
            </Alert>
          ) : (
            <form id="profile-edit-form" onSubmit={onSubmit} className="space-y-4">
              <Card className="border border-border shadow-sm">
                <CardHeader className="border-b border-border/70">
                  <CardTitle className="text-sm">Identity</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4 pt-4">
                  <div className="space-y-1.5">
                    <Label htmlFor="profile-full-name">Full name</Label>
                    <p className="text-xs text-muted-foreground">
                      Display name shown across dashboard and activity logs.
                    </p>
                    <Input
                      id="profile-full-name"
                      {...register("full_name")}
                      aria-invalid={Boolean(errors.full_name)}
                    />
                    {errors.full_name && (
                      <p className="text-xs text-destructive">
                        {errors.full_name.message}
                      </p>
                    )}
                  </div>

                  <div className="grid gap-3 sm:grid-cols-2">
                    <div className="space-y-1.5">
                      <Label htmlFor="profile-email">Email</Label>
                      <Input
                        id="profile-email"
                        value={profile.email}
                        disabled
                        readOnly
                      />
                      <p className="text-xs text-muted-foreground">
                        Email updates are restricted for security.
                      </p>
                    </div>

                    <div className="space-y-1.5">
                      <Label htmlFor="profile-role">Role</Label>
                      <Input
                        id="profile-role"
                        value={profile.role}
                        className="capitalize"
                        disabled
                        readOnly
                      />
                      <p className="text-xs text-muted-foreground">
                        Role is managed by administrators.
                      </p>
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card className="border border-border shadow-sm">
                <CardHeader className="border-b border-border/70">
                  <CardTitle className="text-sm">Security</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4 pt-4">
                  <div className="space-y-1.5">
                    <Label htmlFor="profile-current-password">
                      Current password
                    </Label>
                    <p className="text-xs text-muted-foreground">
                      Required only when changing password.
                    </p>
                    <Input
                      id="profile-current-password"
                      type="password"
                      autoComplete="current-password"
                      {...register("current_password")}
                      aria-invalid={Boolean(errors.current_password)}
                    />
                    {errors.current_password && (
                      <p className="text-xs text-destructive">
                        {errors.current_password.message}
                      </p>
                    )}
                  </div>

                  <div className="space-y-1.5">
                    <Label htmlFor="profile-new-password">New password</Label>
                    <p className="text-xs text-muted-foreground">
                      Use at least 8 characters with uppercase, lowercase, and a
                      number.
                    </p>
                    <Input
                      id="profile-new-password"
                      type="password"
                      autoComplete="new-password"
                      {...register("new_password")}
                      aria-invalid={Boolean(errors.new_password)}
                    />
                    {errors.new_password && (
                      <p className="text-xs text-destructive">
                        {errors.new_password.message}
                      </p>
                    )}
                  </div>

                  <div className="flex items-start gap-2 rounded-md border border-border/70 bg-muted/40 p-3 text-xs text-muted-foreground">
                    <ShieldCheck className="mt-0.5 size-4 text-primary" />
                    Password updates revoke existing refresh sessions for improved
                    account security.
                  </div>
                </CardContent>
              </Card>
            </form>
          )}
        </div>

        <div className="sticky bottom-0 mt-auto border-t border-border bg-background/95 px-6 py-4 backdrop-blur supports-backdrop-filter:bg-background/80">
          <div className="flex items-center justify-end gap-2">
            <Button
              type="button"
              variant="ghost"
              onClick={() => onOpenChange(false)}
            >
              Cancel
            </Button>
            <Button
              type="submit"
              form="profile-edit-form"
              disabled={
                profileQuery.isLoading ||
                profileQuery.isError ||
                updateProfileMutation.isPending ||
                !isDirty
              }
            >
              {updateProfileMutation.isPending ? (
                <>
                  <Spinner className="size-4" />
                  Saving...
                </>
              ) : (
                <>
                  <Save className="size-4" />
                  Save Changes
                </>
              )}
            </Button>
          </div>
        </div>
      </SheetContent>
    </Sheet>
  );
}
