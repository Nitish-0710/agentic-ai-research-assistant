import { apiFetch } from "./client";
import { API_BASE_URL } from "./config";
import {
  CheckpointListResponse,
  WorkflowListResponse,
  WorkflowStateRead,
} from "../types/workflow";

export async function listWorkflowsApi(
  token: string,
  workspaceId: string
): Promise<WorkflowListResponse> {
  return apiFetch<WorkflowListResponse>(
    `/api/v1/workflows?workspace_id=${encodeURIComponent(workspaceId)}`,
    {
      method: "GET",
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );
}

export async function deleteWorkflowApi(
  token: string,
  workflowId: string
): Promise<void> {
  return apiFetch<void>(`/api/v1/workflows/${workflowId}`, {
    method: "DELETE",
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });
}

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
  payload: { max_iterations?: number; background?: boolean } = {}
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
 * Save the draft as .tex, .bib and .docx in the workspace (POST /api/v1/workflows/{id}/export).
 */
export interface SourceEntry {
  id: string;
  label: string;
  text: string;
  url?: string | null;
}

export async function getSourcesApi(
  token: string,
  workflowId: string
): Promise<SourceEntry[]> {
  const res = await fetch(`${API_BASE_URL}/api/v1/workflows/${workflowId}/sources`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) throw new Error("Could not load the sources.");
  return res.json();
}

export async function saveDraftFileApi(
  token: string,
  workflowId: string
): Promise<WorkflowStateRead> {
  return apiFetch<WorkflowStateRead>(`/api/v1/workflows/${workflowId}/draft-file`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });
}

export async function exportWorkflowApi(
  token: string,
  workflowId: string
): Promise<{ files: string[] }> {
  return apiFetch<{ files: string[] }>(`/api/v1/workflows/${workflowId}/export`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
    },
    timeoutMs: 60_000,
  });
}

/**
 * Ask for a change to the draft; it is only proposed (POST /api/v1/workflows/{id}/revise).
 */
export async function reviseWorkflowApi(
  token: string,
  workflowId: string,
  instruction: string
): Promise<WorkflowStateRead> {
  return apiFetch<WorkflowStateRead>(`/api/v1/workflows/${workflowId}/revise`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ instruction }),
    // a local model can take minutes to rewrite
    timeoutMs: 5 * 60_000,
  });
}

/**
 * Accept or discard the proposed change (POST /api/v1/workflows/{id}/revision).
 */
export async function resolveRevisionApi(
  token: string,
  workflowId: string,
  accept: boolean
): Promise<WorkflowStateRead> {
  return apiFetch<WorkflowStateRead>(`/api/v1/workflows/${workflowId}/revision`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ accept }),
  });
}

export async function pauseWorkflowApi(
  token: string,
  workflowId: string
): Promise<WorkflowStateRead> {
  return apiFetch<WorkflowStateRead>(`/api/v1/workflows/${workflowId}/pause`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });
}

export async function resumeWorkflowApi(
  token: string,
  workflowId: string,
  payload: { approved?: boolean; user_input?: string; background?: boolean } = {}
): Promise<WorkflowStateRead> {
  return apiFetch<WorkflowStateRead>(`/api/v1/workflows/${workflowId}/resume`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(payload),
  });
}

export async function cancelWorkflowApi(
  token: string,
  workflowId: string
): Promise<WorkflowStateRead> {
  return apiFetch<WorkflowStateRead>(`/api/v1/workflows/${workflowId}/cancel`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });
}

export interface WorkflowStreamEvent {
  event: string;
  data: Record<string, unknown>;
}

export async function subscribeWorkflowEvents(
  token: string,
  workflowId: string,
  onEvent: (ev: WorkflowStreamEvent) => void,
  signal?: AbortSignal
): Promise<void> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/workflows/${workflowId}/events`,
    {
      method: "GET",
      headers: {
        Authorization: `Bearer ${token}`,
        Accept: "text/event-stream",
      },
      signal,
    }
  );

  if (!response.ok || !response.body) {
    throw new Error(`Failed to subscribe to workflow events (${response.status})`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const chunks = buffer.split("\n\n");
    buffer = chunks.pop() || "";

    for (const chunk of chunks) {
      let eventName = "message";
      let dataStr = "";
      for (const line of chunk.split("\n")) {
        if (line.startsWith("event:")) {
          eventName = line.slice(6).trim();
        } else if (line.startsWith("data:")) {
          dataStr += line.slice(5).trim();
        }
      }
      if (dataStr) {
        try {
          const parsed = JSON.parse(dataStr) as Record<string, unknown>;
          onEvent({ event: eventName, data: parsed });
        } catch {
          // Ignore malformed SSE frame
        }
      }
    }
  }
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
