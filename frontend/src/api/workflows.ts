import { apiFetch } from "./client";
import {
  CheckpointListResponse,
  WorkflowStateRead,
} from "../types/workflow";

/**
 * Create a new research workflow inside an authorized workspace (POST /api/v1/workflows).
 */
export async function createWorkflowApi(
  token: string,
  payload: {
    workspace_id: string;
    goal: string;
    success_criteria?: string[];
  }
): Promise<WorkflowStateRead> {
  return apiFetch<WorkflowStateRead>("/api/v1/workflows", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(payload),
  });
}

/**
 * Start or continue executing a research workflow (POST /api/v1/workflows/{id}/execute).
 */
export async function executeWorkflowApi(
  token: string,
  workflowId: string,
  payload: { max_iterations?: number } = {}
): Promise<WorkflowStateRead> {
  return apiFetch<WorkflowStateRead>(`/api/v1/workflows/${workflowId}/execute`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(payload),
  });
}

/**
 * Retrieve current workflow state and agent results (GET /api/v1/workflows/{id}).
 */
export async function getWorkflowApi(
  token: string,
  workflowId: string
): Promise<WorkflowStateRead> {
  return apiFetch<WorkflowStateRead>(`/api/v1/workflows/${workflowId}`, {
    method: "GET",
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });
}

/**
 * List all checkpoint snapshots for a workflow (GET /api/v1/workflows/{id}/checkpoints).
 */
export async function listCheckpointsApi(
  token: string,
  workflowId: string
): Promise<CheckpointListResponse> {
  return apiFetch<CheckpointListResponse>(
    `/api/v1/workflows/${workflowId}/checkpoints`,
    {
      method: "GET",
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );
}

/**
 * Restore workflow state from a checkpoint (POST /api/v1/workflows/{id}/restore).
 */
export async function restoreCheckpointApi(
  token: string,
  workflowId: string,
  payload: { iteration?: number } = {}
): Promise<WorkflowStateRead> {
  return apiFetch<WorkflowStateRead>(`/api/v1/workflows/${workflowId}/restore`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(payload),
  });
}
