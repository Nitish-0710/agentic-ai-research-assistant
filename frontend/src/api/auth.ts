import { apiFetch } from "./client";
import { LoginRequest, TokenResponse } from "../types/auth";

/**
 * Calls backend POST /api/v1/auth/login per Phase 10.1 & Phase 11.1 API contract.
 */
export async function loginApi(credentials: LoginRequest): Promise<TokenResponse> {
  return apiFetch<TokenResponse>("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify(credentials),
  });
}
