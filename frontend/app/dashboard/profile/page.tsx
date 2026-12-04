"use client";

import * as React from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import {
  CalendarClock,
  Eye,
  EyeOff,
  Fingerprint,
  Mail,
  Save,
  ShieldCheck,
  UserRoundCog,
} from "lucide-react";
import { toast } from "sonner";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { Spinner } from "@/components/ui/spinner";
import { ApiClientError } from "@/features/auth/api";
import { useProfile, useUpdateProfile } from "@/features/auth/hooks";
import {
  profileUpdateSchema,
  type ProfileUpdateFormValues,
} from "@/features/profile";

function formatDateTime(value: string | null): string {
  if (!value) return "Never";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Invalid date";
  return new Intl.DateTimeFormat("en-US", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

export default function DashboardProfilePage() {
  const profileQuery = useProfile();
  const updateProfileMutation = useUpdateProfile();
  const [showCurrentPassword, setShowCurrentPassword] = React.useState(false);
  const [showNewPassword, setShowNewPassword] = React.useState(false);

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
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to update profile. Please try again.";
      toast.error("Profile update failed", { description: message });
    }
  });

  return (
    <div className="mx-auto flex w-full max-w-300 flex-col gap-4">
      <Card className="overflow-hidden border border-border shadow-sm">
        <CardHeader className="border-b border-border/70 bg-[linear-gradient(120deg,hsl(var(--primary)/0.14),hsl(var(--chart-2)/0.18),hsl(var(--chart-5)/0.16))]">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="space-y-2">
              <Badge variant="secondary" className="gap-1">
                <UserRoundCog className="size-3.5" />
                Premium Account Settings
              </Badge>
              <CardTitle className="text-xl">Edit Profile</CardTitle>
              <CardDescription className="max-w-2xl text-foreground/80">
                Curate your identity, strengthen sign-in security, and keep
                account metadata accurate for audit and operational visibility.
              </CardDescription>
            </div>
            <Badge
              variant="outline"
              className="h-fit bg-background/70 backdrop-blur"
            >
              Secure Workspace
            </Badge>
          </div>
        </CardHeader>
      </Card>

      {profileQuery.isLoading ? (
        <Card className="border border-border shadow-sm">
          <CardContent className="space-y-3 pt-6">
            <Skeleton className="h-12 w-full" />
            <Skeleton className="h-44 w-full" />
            <Skeleton className="h-36 w-full" />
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
        <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_330px]">
          <form onSubmit={onSubmit} className="space-y-4">
            <Card className="border border-border shadow-sm">
              <CardHeader className="border-b border-border/70">
                <CardTitle className="text-sm">Identity</CardTitle>
                <CardDescription>
                  Maintain profile details used across dashboard ownership and
                  logs.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4 pt-4">
                <div className="space-y-1.5">
                  <Label htmlFor="profile-full-name">Full name</Label>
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
                      Email updates are restricted for security and compliance.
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
                      Role assignment is controlled by administrators.
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="border border-border shadow-sm">
              <CardHeader className="border-b border-border/70">
                <CardTitle className="text-sm">Password Rotation</CardTitle>
                <CardDescription>
                  Use this section only when you want to change your password.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4 pt-4">
                <div className="space-y-1.5">
                  <Label htmlFor="profile-current-password">
                    Current password
                  </Label>
                  <div className="relative">
                    <Input
                      id="profile-current-password"
                      type={showCurrentPassword ? "text" : "password"}
                      autoComplete="current-password"
                      className="pr-10"
                      {...register("current_password")}
                      aria-invalid={Boolean(errors.current_password)}
                    />
                    <button
                      type="button"
                      aria-label={
                        showCurrentPassword
                          ? "Hide current password"
                          : "Show current password"
                      }
                      onClick={() =>
                        setShowCurrentPassword((visible) => !visible)
                      }
                      className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground transition-colors hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring rounded-sm"
                    >
                      {showCurrentPassword ? (
                        <EyeOff className="size-4" />
                      ) : (
                        <Eye className="size-4" />
                      )}
                    </button>
                  </div>
                  {errors.current_password && (
                    <p className="text-xs text-destructive">
                      {errors.current_password.message}
                    </p>
                  )}
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="profile-new-password">New password</Label>
                  <div className="relative">
                    <Input
                      id="profile-new-password"
                      type={showNewPassword ? "text" : "password"}
                      autoComplete="new-password"
                      className="pr-10"
                      {...register("new_password")}
                      aria-invalid={Boolean(errors.new_password)}
                    />
                    <button
                      type="button"
                      aria-label={
                        showNewPassword
                          ? "Hide new password"
                          : "Show new password"
                      }
                      onClick={() => setShowNewPassword((visible) => !visible)}
                      className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground transition-colors hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring rounded-sm"
                    >
                      {showNewPassword ? (
                        <EyeOff className="size-4" />
                      ) : (
                        <Eye className="size-4" />
                      )}
                    </button>
                  </div>
                  {errors.new_password && (
                    <p className="text-xs text-destructive">
                      {errors.new_password.message}
                    </p>
                  )}
                </div>

                <div className="flex items-start gap-2 rounded-md border border-border/70 bg-muted/40 p-3 text-xs text-muted-foreground">
                  <ShieldCheck className="mt-0.5 size-4 text-primary" />
                  Password updates revoke existing refresh sessions to lower
                  account takeover risk.
                </div>
              </CardContent>
            </Card>

            <div className="flex items-center justify-end">
              <Button
                type="submit"
                disabled={updateProfileMutation.isPending || !isDirty}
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
          </form>

          <aside className="space-y-4">
            <Card className="border border-border shadow-sm">
              <CardHeader className="border-b border-border/70 pb-3">
                <CardTitle className="text-sm">Account Snapshot</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 pt-3 text-xs">
                <div className="flex items-center justify-between gap-3">
                  <span className="inline-flex items-center gap-1.5 text-muted-foreground">
                    <Fingerprint className="size-3.5" /> User ID
                  </span>
                  <span className="font-mono text-[11px]">{profile.id}</span>
                </div>
                <div className="flex items-center justify-between gap-3">
                  <span className="inline-flex items-center gap-1.5 text-muted-foreground">
                    <Mail className="size-3.5" /> Email
                  </span>
                  <span className="truncate font-medium">{profile.email}</span>
                </div>
                <div className="flex items-center justify-between gap-3">
                  <span className="inline-flex items-center gap-1.5 text-muted-foreground">
                    <CalendarClock className="size-3.5" /> Last login
                  </span>
                  <span>{formatDateTime(profile.last_login_at)}</span>
                </div>
                <div className="flex items-center justify-between gap-3">
                  <span className="inline-flex items-center gap-1.5 text-muted-foreground">
                    <CalendarClock className="size-3.5" /> Updated
                  </span>
                  <span>{formatDateTime(profile.updated_at)}</span>
                </div>
              </CardContent>
            </Card>

            <Card className="border border-border shadow-sm">
              <CardHeader className="border-b border-border/70 pb-3">
                <CardTitle className="text-sm">Security Guidance</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 pt-3 text-xs text-muted-foreground">
                <p>
                  Use unique passwords and rotate credentials on role changes.
                </p>
                <p>Avoid sharing admin accounts across operators.</p>
                <p>
                  Contact an administrator if your role does not match your
                  duties.
                </p>
              </CardContent>
            </Card>
          </aside>
        </div>
      )}
    </div>
  );
}
