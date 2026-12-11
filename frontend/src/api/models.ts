import { apiFetch } from "./client";

export interface ModelStatus {
  provider: string;
  writer_model: string;
  coordinator_model: string;
  has_api_key: boolean;
  ollama_running: boolean;
  installed_models: string[];
  ready: boolean;
  message: string;
}

export interface ModelSettings {
  provider: string;
  writer_model: string;
  coordinator_model: string;
  api_key: string;
}

const auth = (token: string) => ({ Authorization: `Bearer ${token}` });

export async function getModelsApi(token: string): Promise<ModelStatus> {
  return apiFetch<ModelStatus>("/api/v1/models", { headers: auth(token), timeoutMs: 20_000 });
}

export async function saveModelsApi(token: string, settings: ModelSettings): Promise<ModelStatus> {
  return apiFetch<ModelStatus>("/api/v1/models", {
    method: "PUT",
    headers: auth(token),
    body: JSON.stringify(settings),
    timeoutMs: 20_000,
  });
}
