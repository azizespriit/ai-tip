"use client";

import * as React from "react";
import Link from "next/link";
import { motion, AnimatePresence } from "motion/react";
import {
  Activity,
  ArrowRight,
  RefreshCcw,
  Search,
  ShieldAlert,
  UserCheck,
  UserX,
  Users,
} from "lucide-react";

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
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { PipelineMonitor } from "@/features/dashboard/ui/PipelineMonitor";
import {
  pageVariants,
  pageTransition,
  cardVariants,
  staggerContainer,
  staggerContainerFast,
  listItemVariants,
  fadeIn,
  slideInLeft,
  slideInDown,
  ease,
  easeSlow,
} from "@/lib/motion";
import { useUsers } from "@/features/users/hooks";
import type { ManagedUser } from "@/features/users/types";
import { DataTable, type DataTableColumn } from "@/shared/ui/data-table";

type StatusFilter = "all" | "active" | "inactive";
type RoleFilter = "all" | "admin" | "analyst" | "viewer";

function formatDateTime(value: string | null): string {
  if (!value) return "Never";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Invalid date";
  return new Intl.DateTimeFormat("en-US", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

function roleBadgeVariant(role: ManagedUser["role"]): "default" | "secondary" | "outline" {
  if (role === "admin") return "default";
  if (role === "analyst") return "secondary";
  return "outline";
}

function MetricCard({
  label,
  value,
  loading,
  description,
  toneClassName,
  icon: Icon,
  delay = 0,
}: {
  label: string;
  value: number;
  loading: boolean;
  description: string;
  toneClassName: string;
  icon: React.ComponentType<{ className?: string }>;
  delay?: number;
}) {
  return (
    <motion.div variants={cardVariants} whileHover="hover" transition={{ ...ease, delay }}>
      <Card className={`border shadow-sm ${toneClassName}`}>
        <CardHeader className="pb-2">
          <CardDescription>{label}</CardDescription>
          <CardTitle className="text-2xl">
            {loading ? (
              <Skeleton className="h-7 w-14" />
            ) : (
              <motion.span
                initial={{ opacity: 0, scale: 0.5 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ type: "spring", stiffness: 400, damping: 20, delay: 0.2 + delay }}
              >
                {value}
              </motion.span>
            )}
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex items-center gap-2 text-xs text-muted-foreground">
            <Icon className="size-4" />
            {description}
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}

export default function AdminDashboardPage() {
  const usersQuery = useUsers();
  const [search, setSearch] = React.useState("");
  const [statusFilter, setStatusFilter] = React.useState<StatusFilter>("all");
  const [roleFilter, setRoleFilter] = React.useState<RoleFilter>("all");

  const users = React.useMemo(() => usersQuery.data ?? [], [usersQuery.data]);
  const activeUsers = users.filter((user) => user.is_active).length;
  const inactiveUsers = users.length - activeUsers;

  const filteredUsers = React.useMemo(() => {
    const normalizedSearch = search.trim().toLowerCase();

    return users
      .filter((user) => {
        const matchesStatus =
          statusFilter === "all"
            ? true
            : statusFilter === "active"
              ? user.is_active
              : !user.is_active;

        const matchesRole =
          roleFilter === "all" ? true : user.role === roleFilter;

        const matchesSearch =
          normalizedSearch.length === 0
            ? true
            : user.full_name.toLowerCase().includes(normalizedSearch) ||
              user.email.toLowerCase().includes(normalizedSearch);

        return matchesStatus && matchesRole && matchesSearch;
      })
      .sort((a, b) => {
        const aStamp = new Date(a.last_login_at ?? a.created_at).getTime();
        const bStamp = new Date(b.last_login_at ?? b.created_at).getTime();
        return bStamp - aStamp;
      });
  }, [search, statusFilter, roleFilter, users]);

  const recentActivity = filteredUsers.slice(0, 5);

  const columns = React.useMemo<DataTableColumn<ManagedUser>[]>(
    () => [
      {
        key: "name",
        header: "Name",
        cell: (user) => (
          <div className="min-w-40">
            <p className="truncate font-medium text-foreground">{user.full_name}</p>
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
          <span className="inline-block max-w-60 truncate">{user.email}</span>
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
        key: "actions",
        header: "Actions",
        headerClassName: "text-right",
        className: "text-right",
        cell: (user) => (
          <Button asChild type="button" size="sm" variant="outline">
            <Link href={`/dashboard/admin/users?focus=${user.id}`}>Review</Link>
          </Button>
        ),
      },
    ],
    []
  );

  return (
    <motion.div
      variants={pageVariants}
      initial="initial"
      animate="animate"
      exit="exit"
      transition={pageTransition}
      className="mx-auto flex w-full max-w-300 flex-col gap-4"
    >
      {/* Header card */}
      <motion.div variants={slideInDown} initial="initial" animate="animate" transition={easeSlow}>
        <Card className="border border-border shadow-sm">
          <CardHeader className="border-b border-border/70 bg-muted/30 pb-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <CardTitle className="text-lg">Admin Control Center</CardTitle>
                <CardDescription>
                  Daily operations dashboard for access governance and user oversight.
                </CardDescription>
              </div>

              <div className="flex items-center gap-2">
                <Tooltip>
                  <TooltipTrigger asChild>
                    <Button type="button" variant="outline" onClick={() => usersQuery.refetch()}>
                      <motion.span whileTap={{ rotate: 360 }} transition={{ duration: 0.5 }}>
                        <RefreshCcw className="size-4" />
                      </motion.span>
                      Refresh Data
                    </Button>
                  </TooltipTrigger>
                  <TooltipContent>Reload user and activity metrics.</TooltipContent>
                </Tooltip>

                <Button asChild>
                  <Link href="/dashboard/admin/users">
                    Open User Management
                    <ArrowRight className="size-4" />
                  </Link>
                </Button>
              </div>
            </div>
          </CardHeader>
        </Card>
      </motion.div>

      {/* Pipeline Monitor */}
      <motion.div variants={fadeIn} initial="initial" animate="animate" transition={{ ...ease, delay: 0.05 }}>
        <PipelineMonitor />
      </motion.div>

      {/* Metric cards */}
      <motion.section
        variants={staggerContainer}
        initial="initial"
        animate="animate"
        className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4"
      >
        <MetricCard
          label="Total Accounts"
          value={users.length}
          loading={usersQuery.isLoading}
          description="All registered users"
          icon={Users}
          toneClassName="border-l-4 border-l-primary bg-primary/5 dark:bg-primary/10"
          delay={0}
        />
        <MetricCard
          label="Active Accounts"
          value={activeUsers}
          loading={usersQuery.isLoading}
          description="Accounts with current access"
          icon={UserCheck}
          toneClassName="border-l-4 border-l-chart-2 bg-chart-2/10 dark:bg-chart-2/20"
          delay={0.06}
        />
        <MetricCard
          label="Inactive Accounts"
          value={inactiveUsers}
          loading={usersQuery.isLoading}
          description="Accounts currently disabled"
          icon={UserX}
          toneClassName="border-l-4 border-l-chart-4 bg-chart-4/10 dark:bg-chart-4/20"
          delay={0.12}
        />
        <MetricCard
          label="Visible Users"
          value={filteredUsers.length}
          loading={usersQuery.isLoading}
          description="Records matching quick filters"
          icon={Activity}
          toneClassName="border-l-4 border-l-chart-5 bg-chart-5/10 dark:bg-chart-5/20"
          delay={0.18}
        />
      </motion.section>

      <motion.div variants={slideInLeft} initial="initial" animate="animate" transition={{ ...ease, delay: 0.15 }}>
      <Card className="border border-border shadow-sm">
        <CardHeader className="border-b border-border/70 pb-4">
          <CardTitle className="text-sm">Search & Filters</CardTitle>
          <CardDescription>
            Quickly narrow user previews by status and keyword.
          </CardDescription>
        </CardHeader>
        <CardContent className="pt-4">
          <div className="grid gap-3 sm:grid-cols-[minmax(240px,1fr)_160px_160px]">
            <InputGroup className="w-full">
              <InputGroupAddon align="inline-start">
                <Search className="size-4" />
              </InputGroupAddon>
              <InputGroupInput
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Search user by name or email"
                aria-label="Search users for dashboard preview"
              />
            </InputGroup>

            <Select
              value={statusFilter}
              onValueChange={(value) => setStatusFilter(value as StatusFilter)}
            >
              <SelectTrigger aria-label="Filter by status">
                <SelectValue placeholder="Status" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Status</SelectItem>
                <SelectItem value="active">Active</SelectItem>
                <SelectItem value="inactive">Inactive</SelectItem>
              </SelectContent>
            </Select>

            <Select
              value={roleFilter}
              onValueChange={(value) => setRoleFilter(value as RoleFilter)}
            >
              <SelectTrigger aria-label="Filter by role">
                <SelectValue placeholder="Role" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Roles</SelectItem>
                <SelectItem value="admin">Admin</SelectItem>
                <SelectItem value="analyst">Analyst</SelectItem>
                <SelectItem value="viewer">Viewer</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>
      </motion.div>

      <AnimatePresence>
        {usersQuery.isError && (
          <motion.div
            variants={fadeIn}
            initial="initial"
            animate="animate"
            exit="exit"
          >
            <Alert variant="destructive">
              <ShieldAlert className="size-4" />
              <AlertTitle>Could not load dashboard metrics</AlertTitle>
              <AlertDescription>
                User service is unavailable right now. Verify backend health and retry.
              </AlertDescription>
            </Alert>
          </motion.div>
        )}
      </AnimatePresence>

      <AnimatePresence mode="wait">
        {usersQuery.isLoading ? (
          <motion.div
            key="skeleton"
            variants={fadeIn}
            initial="initial"
            animate="animate"
            exit="exit"
            className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_320px]"
          >
            <Card className="border border-border shadow-sm">
              <CardHeader>
                <Skeleton className="h-5 w-48" />
              </CardHeader>
              <CardContent className="space-y-2">
                <Skeleton className="h-10 w-full" />
                <Skeleton className="h-10 w-full" />
                <Skeleton className="h-10 w-full" />
              </CardContent>
            </Card>
            <Card className="border border-border shadow-sm">
              <CardHeader>
                <Skeleton className="h-5 w-32" />
              </CardHeader>
              <CardContent className="space-y-2">
                <Skeleton className="h-12 w-full" />
                <Skeleton className="h-12 w-full" />
                <Skeleton className="h-12 w-full" />
              </CardContent>
            </Card>
          </motion.div>
        ) : filteredUsers.length === 0 ? (
          <motion.div
            key="empty"
            variants={fadeIn}
            initial="initial"
            animate="animate"
            exit="exit"
          >
            <Alert>
              <AlertTitle>No users match this dashboard filter</AlertTitle>
              <AlertDescription>
                Clear or broaden your search filters to load user activity previews.
              </AlertDescription>
            </Alert>
          </motion.div>
        ) : (
          <motion.div
            key="content"
            variants={fadeIn}
            initial="initial"
            animate="animate"
            exit="exit"
            className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_320px]"
          >
            <section>
              <DataTable
                data={filteredUsers}
                columns={columns}
                getRowId={(user) => user.id}
                emptyMessage="No user records available."
                pageSizeOptions={[5, 10, 25, 50, 100]}
                initialPageSize={5}
              />
            </section>

            <aside>
              <Card className="border border-border shadow-sm">
                <CardHeader className="border-b border-border/70 pb-3">
                  <CardTitle className="text-sm">Recent Activity Preview</CardTitle>
                  <CardDescription>Last user events in descending order.</CardDescription>
                </CardHeader>
                <CardContent className="space-y-2 pt-3">
                  <motion.div
                    variants={staggerContainerFast}
                    initial="initial"
                    animate="animate"
                    className="space-y-2"
                  >
                    {recentActivity.map((user, i) => {
                      const label = user.last_login_at ? "Last login" : "Created";
                      const activityTime = user.last_login_at ?? user.created_at;
                      return (
                        <motion.div
                          key={user.id}
                          variants={listItemVariants}
                          transition={{ ...ease, delay: i * 0.05 }}
                          className="rounded-md border border-border/70 bg-muted/20 px-3 py-2"
                        >
                          <p className="truncate text-xs font-medium text-foreground">
                            {user.full_name}
                          </p>
                          <p className="truncate text-[11px] text-muted-foreground">
                            {label}: {formatDateTime(activityTime)}
                          </p>
                        </motion.div>
                      );
                    })}
                  </motion.div>
                </CardContent>
              </Card>
            </aside>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}
