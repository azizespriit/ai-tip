import { api } from "@/lib/api-client";
import type {
  BulkUserActionResponse,
  ManagedUser,
  MessageResponse,
  UpdateManagedUserPayload,
} from "./types";

type AuthUserResponse = {
  id: string;
  email: string;
  full_name: string;
  role: ManagedUser["role"];
  is_active: boolean;
  last_login_at: string | null;
  created_at: string;
  updated_at: string;
};

type AuthUsersListResponse = {
  users: AuthUserResponse[];
};

function mapAuthUserToManaged(user: AuthUserResponse): ManagedUser {
  return {
    id: user.id,
    email: user.email,
    full_name: user.full_name,
    role: user.role,
    is_active: user.is_active,
    last_login_at: user.last_login_at ?? null,
    created_at: user.created_at,
  };
}

export async function listUsersApi(): Promise<ManagedUser[]> {
  const response = await api.get<AuthUsersListResponse>("/auth/users");
  return response.users.map(mapAuthUserToManaged);
}

export async function deactivateUserApi(userId: string): Promise<MessageResponse> {
  await api.patch<AuthUserResponse>(`/auth/users/${userId}`, { is_active: false });
  return { message: "User deactivated." };
}

export async function deleteUserApi(userId: string): Promise<MessageResponse> {
  return api.delete<MessageResponse>(`/auth/users/${userId}`);
}

export async function bulkDeactivateUsersApi(
  userIds: string[]
): Promise<BulkUserActionResponse> {
  const results = await Promise.allSettled(
    userIds.map((userId) =>
      api.patch<AuthUserResponse>(`/auth/users/${userId}`, { is_active: false })
    )
  );
  const processed = results.filter((result) => result.status === "fulfilled").length;
  const skipped = userIds.length - processed;
  return {
    requested: userIds.length,
    processed,
    skipped,
    message: `Bulk deactivation finished: ${processed} processed, ${skipped} skipped.`,
  };
}

export async function bulkDeleteUsersApi(
  userIds: string[]
): Promise<BulkUserActionResponse> {
  return api.post<BulkUserActionResponse>("/auth/users/bulk-delete", {
    user_ids: userIds,
  });
}

export async function updateUserApi(
  userId: string,
  payload: UpdateManagedUserPayload
): Promise<ManagedUser> {
  const backendPayload: { role?: ManagedUser["role"]; is_active?: boolean } = {};
  if (payload.role !== undefined) {
    backendPayload.role = payload.role;
  }
  if (payload.is_active !== undefined) {
    backendPayload.is_active = payload.is_active;
  }
  if (Object.keys(backendPayload).length === 0) {
    throw new Error("No supported fields to update. Allowed fields: role, is_active.");
  }

  const updated = await api.patch<AuthUserResponse>(`/auth/users/${userId}`, backendPayload);
  return mapAuthUserToManaged(updated);
}
