import { apiFetch } from "./client";
import {
  Workspace,
  WorkspaceCreateRequest,
  WorkspaceListResponse,
} from "../types/workspace";

/**
 * List workspaces belonging to the authenticated user (GET /api/v1/workspaces).
 */
export async function listWorkspacesApi(token: string): Promise<WorkspaceListResponse> {
  return apiFetch<WorkspaceListResponse>("/api/v1/workspaces", {
    method: "GET",
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });
}

/**
 * Register a new research workspace (POST /api/v1/workspaces).
 */
export async function createWorkspaceApi(
  token: string,
  payload: WorkspaceCreateRequest
): Promise<Workspace> {
  return apiFetch<Workspace>("/api/v1/workspaces", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(payload),
  });
}

/**
 * Retrieve details of a workspace by ID (GET /api/v1/workspaces/{id}).
 */
export async function getWorkspaceApi(
  token: string,
  workspaceId: string
): Promise<Workspace> {
  return apiFetch<Workspace>(`/api/v1/workspaces/${workspaceId}`, {
    method: "GET",
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });
}

/**
 * Delete a workspace registration (DELETE /api/v1/workspaces/{id}).
 */
export async function deleteWorkspaceApi(
  token: string,
  workspaceId: string
): Promise<void> {
  return apiFetch<void>(`/api/v1/workspaces/${workspaceId}`, {
    method: "DELETE",
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });
}
