import type { UserRole } from "@/features/auth/types";

export interface ManagedUser {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  last_login_at: string | null;
  created_at: string;
}

export interface UpdateManagedUserPayload {
  role?: UserRole;
  is_active?: boolean;
}

export interface MessageResponse {
  message: string;
}

export interface BulkUserActionResponse {
  requested: number;
  processed: number;
  skipped: number;
  message: string;
}
