"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useAuthStore } from "./store";
import {
  clearTokens,
  fetchCurrentUser,
  fetchProfileApi,
  loginApi,
  logoutApi,
  registerApi,
  setAccessToken,
  updateProfileApi,
} from "./api";
import type {
  LoginPayload,
  RegisterPayload,
  UpdateProfilePayload,
} from "./types";

export const AUTH_PROFILE_QUERY_KEY = ["auth", "profile"] as const;

export function useProfile(options?: { enabled?: boolean }) {
  const { user, setUser, clearUser } = useAuthStore();
  const currentUserId = user?.id ?? null;

  return useQuery({
    queryKey: AUTH_PROFILE_QUERY_KEY,
    queryFn: async () => {
      const profile = await fetchProfileApi();
      if (currentUserId && profile.id !== currentUserId) {
        clearTokens();
        clearUser();
        throw new Error("Session mismatch detected. Please sign in again.");
      }
      setUser(profile);
      return profile;
    },
    staleTime: 0,
    gcTime: 5 * 60 * 1000,
    refetchOnMount: "always",
    enabled: options?.enabled ?? true,
  });
}

// Backward-compatible hook name; now reuses the single profile source of truth.
export function useCurrentUser(options?: { enabled?: boolean }) {
  return useProfile(options);
}

export function useLogin() {
  const queryClient = useQueryClient();
  const { setUser } = useAuthStore();

  return useMutation({
    mutationFn: async (payload: LoginPayload) => {
      const tokens = await loginApi(payload);
      setAccessToken(tokens.access_token);
      try {
        return await fetchCurrentUser();
      } catch (error) {
        clearTokens();
        throw error;
      }
    },
    onSuccess: (user) => {
      queryClient.clear();
      setUser(user);
      queryClient.setQueryData(AUTH_PROFILE_QUERY_KEY, user);
    },
  });
}

export function useRegister() {
  return useMutation({
    mutationFn: (payload: RegisterPayload) => registerApi(payload),
  });
}

export function useLogout() {
  const queryClient = useQueryClient();
  const { clearUser } = useAuthStore();

  return useMutation({
    mutationFn: logoutApi,
    onSuccess: () => {
      clearUser();
      queryClient.clear();
    },
  });
}

export function useUpdateProfile() {
  const queryClient = useQueryClient();
  const { setUser } = useAuthStore();

  return useMutation({
    mutationFn: (payload: UpdateProfilePayload) => updateProfileApi(payload),
    onSuccess: (profile) => {
      setUser(profile);
      queryClient.setQueryData(AUTH_PROFILE_QUERY_KEY, profile);
      queryClient.invalidateQueries({ queryKey: AUTH_PROFILE_QUERY_KEY });
    },
  });
}
