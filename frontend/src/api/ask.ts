import { apiFetch } from "./client";

export async function askWorkspaceApi(
  token: string,
  workspaceId: string,
  question: string
): Promise<{ answer: string; sources: string[] }> {
  return apiFetch<{ answer: string; sources: string[] }>(
    `/api/v1/workspaces/${workspaceId}/ask`,
    {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: JSON.stringify({ question }),
      timeoutMs: 240_000,
    }
  );
}
