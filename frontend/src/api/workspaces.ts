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
    // The folder is indexed before the response is sent
    timeoutMs: 10 * 60_000,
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

/**
 * Retrieve actual file tree for an authorized workspace (GET /api/v1/workspaces/{id}/files/tree).
 */
export async function fetchFileTreeApi(
  token: string,
  workspaceId: string,
  subpath: string = "",
  recursive: boolean = true
): Promise<import("../types/workspace").FileTreeItem[]> {
  const params = new URLSearchParams();
  if (subpath) params.set("path", subpath);
  params.set("recursive", String(recursive));

  return apiFetch<import("../types/workspace").FileTreeItem[]>(
    `/api/v1/workspaces/${workspaceId}/files/tree?${params.toString()}`,
    {
      method: "GET",
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );
}

/**
 * Read text content of a workspace file (GET /api/v1/workspaces/{id}/files/content).
 */
export async function readFileContentApi(
  token: string,
  workspaceId: string,
  relativePath: string
): Promise<import("../types/workspace").FileContentRead> {
  const params = new URLSearchParams({ path: relativePath });
  return apiFetch<import("../types/workspace").FileContentRead>(
    `/api/v1/workspaces/${workspaceId}/files/content?${params.toString()}`,
    {
      method: "GET",
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );
}

/**
 * Write or update text content of a workspace file (PUT /api/v1/workspaces/{id}/files/content).
 */
export async function writeFileContentApi(
  token: string,
  workspaceId: string,
  relativePath: string,
  content: string
): Promise<import("../types/workspace").FileContentRead> {
  return apiFetch<import("../types/workspace").FileContentRead>(
    `/api/v1/workspaces/${workspaceId}/files/content`,
    {
      method: "PUT",
      headers: {
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({ relative_path: relativePath, content }),
    }
  );
}

/**
 * Create a new file or directory in workspace (POST /api/v1/workspaces/{id}/files/create).
 */
export async function createFileOrDirApi(
  token: string,
  workspaceId: string,
  relativePath: string,
  isDir: boolean = false,
  content: string = ""
): Promise<import("../types/workspace").FileTreeItem> {
  return apiFetch<import("../types/workspace").FileTreeItem>(
    `/api/v1/workspaces/${workspaceId}/files/create`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({
        relative_path: relativePath,
        is_dir: isDir,
        content,
      }),
    }
  );
}

/**
 * Rename or move a file or directory in workspace (POST /api/v1/workspaces/{id}/files/rename).
 */
export async function renameFileOrDirApi(
  token: string,
  workspaceId: string,
  oldPath: string,
  newPath: string
): Promise<import("../types/workspace").FileTreeItem> {
  return apiFetch<import("../types/workspace").FileTreeItem>(
    `/api/v1/workspaces/${workspaceId}/files/rename`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({
        old_path: oldPath,
        new_path: newPath,
      }),
    }
  );
}

/**
 * Delete a file or directory in workspace (DELETE /api/v1/workspaces/{id}/files).
 */
export async function deleteFileOrDirApi(
  token: string,
  workspaceId: string,
  relativePath: string
): Promise<import("../types/workspace").FileDeleteResponse> {
  const params = new URLSearchParams({ path: relativePath });
  return apiFetch<import("../types/workspace").FileDeleteResponse>(
    `/api/v1/workspaces/${workspaceId}/files?${params.toString()}`,
    {
      method: "DELETE",
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );
}

