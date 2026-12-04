"use client";

import * as React from "react";
import {
  AlertTriangle,
  Filter,
  RefreshCcw,
  Search,
  Trash2,
  UserCheck,
  UserX,
  Users,
} from "lucide-react";
import { toast } from "sonner";

import {
  Alert,
  AlertAction,
  AlertDescription,
  AlertTitle,
} from "@/components/ui/alert";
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
import {
  InputGroup,
  InputGroupAddon,
  InputGroupInput,
} from "@/components/ui/input-group";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { useAuthStore } from "@/features/auth/store";
import { DataTable, type DataTableColumn } from "@/shared/ui/data-table";
import {
  useBulkDeactivateUsers,
  useBulkDeleteUsers,
  useDeactivateUser,
  useDeleteUser,
  useUpdateUser,
  useUsers,
} from "../hooks";
import type { ManagedUser, UpdateManagedUserPayload } from "../types";
import { EditUserSheet } from "./EditUserSheet";

type StatusFilter = "all" | "active" | "inactive";
type RoleFilter = "all" | ManagedUser["role"];
type ActivityFilter =
  | "all"
  | "recent_login"
  | "stale_login"
  | "never_logged_in";

function formatDateTime(value: string | null): string {
  if (!value) return "Never";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Invalid date";
  return new Intl.DateTimeFormat("en-US", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

function roleBadgeVariant(
  role: ManagedUser["role"],
): "default" | "secondary" | "outline" {
  if (role === "admin") return "default";
  if (role === "analyst") return "secondary";
  return "outline";
}

function filterUsers(
  users: ManagedUser[],
  filters: {
    status: StatusFilter;
    role: RoleFilter;
    activity: ActivityFilter;
    query: string;
    createdFrom: string;
    createdTo: string;
  },
) {
  const { status, role, activity, query, createdFrom, createdTo } = filters;
  const normalizedQuery = query.trim().toLowerCase();
  const now = Date.now();
  const thirtyDaysMs = 30 * 24 * 60 * 60 * 1000;

  return users.filter((user) => {
    const matchesStatus =
      status === "all"
        ? true
        : status === "active"
          ? user.is_active
          : !user.is_active;

    const matchesRole = role === "all" ? true : user.role === role;

    const createdAt = new Date(user.created_at);
    const createdFromDate = createdFrom
      ? new Date(`${createdFrom}T00:00:00`)
      : null;
    const createdToDate = createdTo ? new Date(`${createdTo}T23:59:59`) : null;

    const matchesCreatedDate =
      (createdFromDate ? createdAt >= createdFromDate : true) &&
      (createdToDate ? createdAt <= createdToDate : true);

    const lastLoginTimestamp = user.last_login_at
      ? new Date(user.last_login_at).getTime()
      : null;

    const matchesActivity =
      activity === "all"
        ? true
        : activity === "never_logged_in"
          ? lastLoginTimestamp === null
          : activity === "recent_login"
            ? lastLoginTimestamp !== null &&
              now - lastLoginTimestamp <= thirtyDaysMs
            : lastLoginTimestamp !== null &&
              now - lastLoginTimestamp > thirtyDaysMs;

    const matchesQuery =
      normalizedQuery.length === 0
        ? true
        : user.full_name.toLowerCase().includes(normalizedQuery) ||
          user.email.toLowerCase().includes(normalizedQuery);

    return (
      matchesStatus &&
      matchesRole &&
      matchesActivity &&
      matchesCreatedDate &&
      matchesQuery
    );
  });
}

function MetricCard({
  label,
  value,
  description,
  loading,
  toneClassName,
  icon: Icon,
}: {
  label: string;
  value: number;
  description: string;
  loading: boolean;
  toneClassName: string;
  icon: React.ComponentType<{ className?: string }>;
}) {
  return (
    <Card className={`border shadow-sm ${toneClassName}`}>
      <CardHeader className="pb-2">
        <CardDescription>{label}</CardDescription>
        <CardTitle className="text-xl">
          {loading ? <Skeleton className="h-7 w-14" /> : value}
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="flex items-center gap-2 text-xs text-muted-foreground">
          <Icon className="size-4" />
          {description}
        </div>
      </CardContent>
    </Card>
  );
}

export function UserManagementPage() {
  const currentUser = useAuthStore((state) => state.user);
  const usersQuery = useUsers();
  const deactivateUserMutation = useDeactivateUser();
  const deleteUserMutation = useDeleteUser();
  const bulkDeactivateUsersMutation = useBulkDeactivateUsers();
  const bulkDeleteUsersMutation = useBulkDeleteUsers();
  const updateUserMutation = useUpdateUser();

  const [selectedUser, setSelectedUser] = React.useState<ManagedUser | null>(
    null,
  );
  const [statusFilter, setStatusFilter] = React.useState<StatusFilter>("all");
  const [roleFilter, setRoleFilter] = React.useState<RoleFilter>("all");
  const [activityFilter, setActivityFilter] =
    React.useState<ActivityFilter>("all");
  const [createdFrom, setCreatedFrom] = React.useState("");
  const [createdTo, setCreatedTo] = React.useState("");
  const [searchQuery, setSearchQuery] = React.useState("");

  const getRowId = React.useCallback((user: ManagedUser) => user.id, []);
  const users = React.useMemo(() => usersQuery.data ?? [], [usersQuery.data]);

  const filteredUsers = React.useMemo(
    () =>
      filterUsers(users, {
        status: statusFilter,
        role: roleFilter,
        activity: activityFilter,
        query: searchQuery,
        createdFrom,
        createdTo,
      }),
    [
      activityFilter,
      createdFrom,
      createdTo,
      roleFilter,
      searchQuery,
      statusFilter,
      users,
    ],
  );

  const hasActiveFilters =
    statusFilter !== "all" ||
    roleFilter !== "all" ||
    activityFilter !== "all" ||
    searchQuery.trim().length > 0 ||
    createdFrom.length > 0 ||
    createdTo.length > 0;

  const activeFilterCount = [
    statusFilter !== "all",
    roleFilter !== "all",
    activityFilter !== "all",
    searchQuery.trim().length > 0,
    createdFrom.length > 0,
    createdTo.length > 0,
  ].filter(Boolean).length;

  const totalUsersCount = users.length;
  const activeUsersCount = users.filter((user) => user.is_active).length;
  const inactiveUsersCount = totalUsersCount - activeUsersCount;

  const clearFilters = () => {
    setStatusFilter("all");
    setRoleFilter("all");
    setActivityFilter("all");
    setSearchQuery("");
    setCreatedFrom("");
    setCreatedTo("");
  };

  const handleDeactivateUser = async (user: ManagedUser) => {
    if (!user.is_active) {
      toast.info("No action needed", {
        description: "This user is already inactive.",
      });
      return;
    }

    if (currentUser?.id === user.id) {
      toast.error("Action blocked", {
        description: "You cannot deactivate your own account.",
      });
      return;
    }

    try {
      const response = await deactivateUserMutation.mutateAsync(user.id);
      toast.success("User deactivated", { description: response.message });

      setSelectedUser((previous) => {
        if (!previous || previous.id !== user.id) return previous;
        return { ...previous, is_active: false };
      });
    } catch (error) {
      const message =
        error instanceof Error ? error.message : "Failed to deactivate user.";
      toast.error("Action failed", { description: message });
    }
  };

  const handleDeleteUser = async (user: ManagedUser) => {
    if (currentUser?.id === user.id) {
      toast.error("Action blocked", {
        description: "You cannot delete your own account.",
      });
      throw new Error("Cannot delete current user");
    }

    try {
      const response = await deleteUserMutation.mutateAsync(user.id);
      toast.success("User deleted", { description: response.message });

      setSelectedUser((previous) =>
        previous?.id === user.id ? null : previous,
      );
    } catch (error) {
      const message =
        error instanceof Error ? error.message : "Failed to delete user.";
      toast.error("Action failed", { description: message });
      throw error;
    }
  };

  const handleSaveUser = async (
    user: ManagedUser,
    payload: UpdateManagedUserPayload,
  ) => {
    try {
      const updated = await updateUserMutation.mutateAsync({
        userId: user.id,
        payload,
      });
      setSelectedUser(updated);
      toast.success("User updated", {
        description: "Changes were saved successfully.",
      });
    } catch (error) {
      const message =
        error instanceof Error ? error.message : "Failed to update user.";
      toast.error("Update failed", { description: message });
      throw error;
    }
  };

  const handleBulkDeactivate = async (selectedRows: ManagedUser[]) => {
    const userIds = selectedRows
      .filter((user) => user.is_active && user.id !== currentUser?.id)
      .map((user) => user.id);

    if (userIds.length === 0) {
      toast.info("No eligible users", {
        description: "Select active users other than your own account.",
      });
      return false;
    }

    try {
      const response = await bulkDeactivateUsersMutation.mutateAsync({
        userIds,
      });
      toast.success("Bulk deactivation completed", {
        description: response.message,
      });
      return true;
    } catch (error) {
      const message =
        error instanceof Error ? error.message : "Bulk deactivation failed.";
      toast.error("Action failed", { description: message });
      return false;
    }
  };

  const handleBulkDelete = async (selectedRows: ManagedUser[]) => {
    const usersToDelete = selectedRows.filter(
      (user) => user.id !== currentUser?.id,
    );

    if (usersToDelete.length === 0) {
      toast.info("No eligible users", {
        description: "You cannot delete your own account.",
      });
      return false;
    }

    const confirmed = window.confirm(
      `Delete ${usersToDelete.length} selected user account(s) permanently? This action cannot be undone.`,
    );
    if (!confirmed) return false;

    try {
      const response = await bulkDeleteUsersMutation.mutateAsync({
        userIds: usersToDelete.map((user) => user.id),
      });
      toast.success("Bulk deletion completed", {
        description: response.message,
      });

      const deletedUserIdSet = new Set(usersToDelete.map((user) => user.id));
      setSelectedUser((previous) =>
        previous && deletedUserIdSet.has(previous.id) ? null : previous,
      );
      return true;
    } catch (error) {
      const message =
        error instanceof Error ? error.message : "Bulk deletion failed.";
      toast.error("Action failed", { description: message });
      return false;
    }
  };

  const columns = React.useMemo<DataTableColumn<ManagedUser>[]>(
    () => [
      {
        key: "name",
        header: "Name",
        cell: (user) => (
          <div className="min-w-40">
            <p className="truncate font-medium text-foreground">
              {user.full_name}
            </p>
            <p className="truncate text-[11px] text-muted-foreground md:hidden">
              {user.email}
            </p>
          </div>
        ),
      },
      {
        key: "email",
        header: "Email",
        hiddenBelow: "md",
        cell: (user) => (
          <span className="inline-block max-w-55 truncate">{user.email}</span>
        ),
      },
      {
        key: "role",
        header: "Role",
        hiddenBelow: "sm",
        cell: (user) => (
          <Badge variant={roleBadgeVariant(user.role)}>
            {user.role.charAt(0).toUpperCase() + user.role.slice(1)}
          </Badge>
        ),
      },
      {
        key: "status",
        header: "Status",
        cell: (user) => (
          <Badge variant={user.is_active ? "default" : "outline"}>
            {user.is_active ? "Active" : "Inactive"}
          </Badge>
        ),
      },
      {
        key: "last_login",
        header: "Last Login",
        hiddenBelow: "lg",
        cell: (user) => formatDateTime(user.last_login_at),
      },
      {
        key: "created_at",
        header: "Created",
        hiddenBelow: "lg",
        cell: (user) => formatDateTime(user.created_at),
      },
      {
        key: "actions",
        header: "Actions",
        headerClassName: "text-right",
        className: "text-right",
        cell: (user) => (
          <Tooltip>
            <TooltipTrigger asChild>
              <Button
                type="button"
                size="sm"
                variant="outline"
                onClick={() => setSelectedUser(user)}
              >
                Manage
              </Button>
            </TooltipTrigger>
            <TooltipContent side="left">
              Open user access controls and account settings.
            </TooltipContent>
          </Tooltip>
        ),
      },
    ],
    [],
  );

  const emptyMessage = hasActiveFilters
    ? "No users match your current filters. Clear filters and try again."
    : "No users are available yet.";

  return (
    <>
      <div className="mx-auto flex w-full max-w-300 flex-col gap-4">
        <section className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <MetricCard
            label="Total Accounts"
            value={totalUsersCount}
            description="Registered user accounts"
            loading={usersQuery.isLoading}
            icon={Users}
            toneClassName="border-l-4 border-l-primary bg-primary/5 dark:bg-primary/10"
          />
          <MetricCard
            label="Active Accounts"
            value={activeUsersCount}
            description="Accounts with current access"
            loading={usersQuery.isLoading}
            icon={UserCheck}
            toneClassName="border-l-4 border-l-chart-2 bg-chart-2/10 dark:bg-chart-2/20"
          />
          <MetricCard
            label="Inactive Accounts"
            value={inactiveUsersCount}
            description="Accounts blocked from access"
            loading={usersQuery.isLoading}
            icon={UserX}
            toneClassName="border-l-4 border-l-chart-4 bg-chart-4/10 dark:bg-chart-4/20"
          />
          <MetricCard
            label="Filtered Result"
            value={filteredUsers.length}
            description="Records matching current filters"
            loading={usersQuery.isLoading}
            icon={Filter}
            toneClassName="border-l-4 border-l-chart-5 bg-chart-5/10 dark:bg-chart-5/20"
          />
        </section>

        <Card className="border border-border shadow-sm">
          <CardHeader className="border-b border-border/70 pb-4">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="space-y-1">
                <CardTitle className="text-sm">Filter Toolbar</CardTitle>
                <CardDescription>
                  Search and narrow by role, status, activity, and account
                  creation date.
                </CardDescription>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <Badge
                  variant={hasActiveFilters ? "secondary" : "outline"}
                  className="gap-1"
                >
                  <Filter className="size-3.5" />
                  {activeFilterCount} active filter
                  {activeFilterCount === 1 ? "" : "s"}
                </Badge>
                <Badge variant="outline">
                  {filteredUsers.length} visible users
                </Badge>
                <Tooltip>
                  <TooltipTrigger asChild>
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      onClick={() => usersQuery.refetch()}
                    >
                      <RefreshCcw className="size-4" />
                      Refresh
                    </Button>
                  </TooltipTrigger>
                  <TooltipContent>
                    Reload users and activity data.
                  </TooltipContent>
                </Tooltip>
                <Tooltip>
                  <TooltipTrigger asChild>
                    <Button
                      type="button"
                      size="sm"
                      variant="ghost"
                      disabled={!hasActiveFilters}
                      onClick={clearFilters}
                    >
                      Clear Filters
                    </Button>
                  </TooltipTrigger>
                  <TooltipContent>Reset all active filters.</TooltipContent>
                </Tooltip>
              </div>
            </div>
          </CardHeader>
          <CardContent className="space-y-3 pt-4">
            <div className="grid gap-3 xl:grid-cols-[minmax(220px,1fr)_minmax(150px,190px)_minmax(170px,230px)_minmax(140px,170px)_minmax(140px,170px)]">
              <InputGroup className="w-full">
                <InputGroupAddon align="inline-start">
                  <Search className="size-4" />
                </InputGroupAddon>
                <InputGroupInput
                  value={searchQuery}
                  onChange={(event) => setSearchQuery(event.target.value)}
                  placeholder="Search by name or email"
                  aria-label="Search users"
                />
              </InputGroup>

              <Select
                value={roleFilter}
                onValueChange={(value) => setRoleFilter(value as RoleFilter)}
              >
                <SelectTrigger className="w-full" aria-label="Filter by role">
                  <SelectValue placeholder="Role" />
                </SelectTrigger>
                <SelectContent align="start">
                  <SelectItem value="all">All Roles</SelectItem>
                  <SelectItem value="admin">Admin</SelectItem>
                  <SelectItem value="analyst">Analyst</SelectItem>
                  <SelectItem value="viewer">Viewer</SelectItem>
                </SelectContent>
              </Select>

              <Select
                value={activityFilter}
                onValueChange={(value) =>
                  setActivityFilter(value as ActivityFilter)
                }
              >
                <SelectTrigger
                  className="w-full"
                  aria-label="Filter by login activity"
                >
                  <SelectValue placeholder="Activity" />
                </SelectTrigger>
                <SelectContent align="start">
                  <SelectItem value="all">All Activity</SelectItem>
                  <SelectItem value="recent_login">Recent Login</SelectItem>
                  <SelectItem value="stale_login">Stale Login</SelectItem>
                  <SelectItem value="never_logged_in">
                    Never Logged In
                  </SelectItem>
                </SelectContent>
              </Select>

              <Input
                type="date"
                value={createdFrom}
                onChange={(event) => setCreatedFrom(event.target.value)}
                aria-label="Created from date"
              />

              <Input
                type="date"
                value={createdTo}
                onChange={(event) => setCreatedTo(event.target.value)}
                aria-label="Created to date"
              />
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3">
              <Tabs
                value={statusFilter}
                onValueChange={(value) =>
                  setStatusFilter(value as StatusFilter)
                }
              >
                <TabsList>
                  <TabsTrigger value="all">All ({totalUsersCount})</TabsTrigger>
                  <TabsTrigger value="active">
                    Active ({activeUsersCount})
                  </TabsTrigger>
                  <TabsTrigger value="inactive">
                    Inactive ({inactiveUsersCount})
                  </TabsTrigger>
                </TabsList>
              </Tabs>

              {hasActiveFilters && (
                <Badge variant="outline" className="text-xs">
                  Filters applied
                </Badge>
              )}
            </div>
          </CardContent>
        </Card>

        {usersQuery.isError && (
          <Alert variant="destructive">
            <AlertTriangle className="size-4" />
            <AlertTitle>Unable to fetch users</AlertTitle>
            <AlertDescription>
              Backend request failed. Verify the API is running, then retry.
            </AlertDescription>
            <AlertAction>
              <Button
                type="button"
                size="sm"
                variant="outline"
                onClick={() => usersQuery.refetch()}
              >
                Retry
              </Button>
            </AlertAction>
          </Alert>
        )}

        {!usersQuery.isLoading &&
          filteredUsers.length === 0 &&
          hasActiveFilters && (
            <Alert>
              <AlertTitle>No users match current filters</AlertTitle>
              <AlertDescription>
                Try broadening your filters or clear them to view all users.
              </AlertDescription>
              <AlertAction>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={clearFilters}
                >
                  Reset Filters
                </Button>
              </AlertAction>
            </Alert>
          )}

        <section>
          <DataTable
            data={filteredUsers}
            columns={columns}
            getRowId={getRowId}
            isLoading={usersQuery.isLoading}
            emptyMessage={emptyMessage}
            renderBulkActions={(selectedRows, clearSelection) => (
              <>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={async () => {
                    const completed = await handleBulkDeactivate(selectedRows);
                    if (completed) clearSelection();
                  }}
                  disabled={
                    bulkDeactivateUsersMutation.isPending ||
                    bulkDeleteUsersMutation.isPending
                  }
                >
                  <AlertTriangle className="size-4" />
                  {bulkDeactivateUsersMutation.isPending
                    ? "Processing..."
                    : "Deactivate Selected"}
                </Button>
                <Button
                  type="button"
                  size="sm"
                  variant="destructive"
                  onClick={async () => {
                    const completed = await handleBulkDelete(selectedRows);
                    if (completed) clearSelection();
                  }}
                  disabled={
                    bulkDeleteUsersMutation.isPending ||
                    bulkDeactivateUsersMutation.isPending
                  }
                >
                  <Trash2 className="size-4" />
                  {bulkDeleteUsersMutation.isPending
                    ? "Deleting..."
                    : "Delete Selected"}
                </Button>
              </>
            )}
          />
        </section>
      </div>

      <EditUserSheet
        open={Boolean(selectedUser)}
        user={selectedUser}
        onOpenChange={(open) => {
          if (!open) setSelectedUser(null);
        }}
        onDeactivate={async (user) => {
          await handleDeactivateUser(user);
        }}
        onDelete={async (user) => {
          await handleDeleteUser(user);
        }}
        onSave={handleSaveUser}
        isDeactivating={deactivateUserMutation.isPending}
        isDeleting={deleteUserMutation.isPending}
        isSaving={updateUserMutation.isPending}
        isCurrentUser={selectedUser?.id === currentUser?.id}
      />
    </>
  );
}
