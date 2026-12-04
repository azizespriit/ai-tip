import { api, ApiClientError } from "@/lib/api-client";
import type {
  LoginPayload,
  Profile,
  RegisterPayload,
  TokenResponse,
  UpdateProfilePayload,
  User,
} from "./types";
import { clearTokens, setAccessToken } from "./token-storage";

type LoginApiResponse = TokenResponse & { user: User };
type RegisterApiResponse = { user: User };
type MeApiResponse = { user: User };

function toProfile(user: User): Profile {
  return {
    ...user,
    last_login_at: null,
  };
}

export async function loginApi(payload: LoginPayload): Promise<LoginApiResponse> {
  return api.post<LoginApiResponse>("/auth/login", payload);
}

export async function registerApi(payload: RegisterPayload): Promise<User> {
  const response = await api.post<RegisterApiResponse>("/auth/register", payload);
  return response.user;
}

export async function fetchCurrentUser(): Promise<User> {
  const response = await api.get<MeApiResponse>("/auth/me");
  return response.user;
}

export async function fetchProfileApi(): Promise<Profile> {
  const response = await api.get<MeApiResponse>("/auth/me");
  return toProfile(response.user);
}

export async function updateProfileApi(
  payload: UpdateProfilePayload
): Promise<Profile> {
  throw new ApiClientError(405, {
    message:
      "Profile update endpoint is not available in current backend auth contract (/api/v1/auth).",
    payload,
  });
}

export async function logoutApi(): Promise<void> {
  try {
    await api.post("/auth/logout");
  } catch {
    // Swallow and clear local access token regardless.
  }
  clearTokens();
}

export { setAccessToken, clearTokens, ApiClientError };
