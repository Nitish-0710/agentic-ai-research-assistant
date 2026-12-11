import { apiFetch } from "./client";
import { LoginRequest, TokenResponse } from "../types/auth";

/**
 * Calls backend POST /api/v1/auth/login per Phase 10.1 & Phase 11.1 API contract.
 */
export async function setupStatusApi(): Promise<{ needs_account: boolean }> {
  return apiFetch<{ needs_account: boolean }>("/api/v1/auth/setup");
}

/** Create the first account; the backend refuses once any account exists. */
export async function createFirstAccountApi(
  credentials: LoginRequest
): Promise<TokenResponse> {
  return apiFetch<TokenResponse>("/api/v1/auth/setup", {
    method: "POST",
    body: JSON.stringify(credentials),
  });
}

export async function changePasswordApi(
  token: string,
  currentPassword: string,
  newPassword: string
): Promise<void> {
  await apiFetch<void>("/api/v1/auth/password", {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
    body: JSON.stringify({
      current_password: currentPassword,
      new_password: newPassword,
    }),
  });
}

export async function loginApi(credentials: LoginRequest): Promise<TokenResponse> {
  return apiFetch<TokenResponse>("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify(credentials),
  });
}
