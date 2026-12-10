import { API_BASE_URL } from "./config";

type FetchOptions = Parameters<typeof fetch>[1];

export interface ApiErrorResponse {
  detail?: string | Array<{ msg: string }>;
  error?: {
    code?: string;
    message?: string;
  };
  message?: string;
}

export class ApiError extends Error {
  status: number;
  data?: ApiErrorResponse;

  constructor(message: string, status: number, data?: ApiErrorResponse) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.data = data;
  }
}

/**
 * Standard fetch wrapper handling HTTP status codes, authorization headers, 204 No Content, error extraction, and JSON parsing.
 */
export async function apiFetch<T>(
  endpoint: string,
  options: FetchOptions = {}
): Promise<T> {
  const url = `${API_BASE_URL}${endpoint}`;
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options?.headers as Record<string, string> | undefined),
  };

  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 15000);

    const response = await fetch(url, {
      ...options,
      headers,
      signal: controller.signal,
    });

    clearTimeout(timeoutId);

    if (!response.ok) {
      let errorData: ApiErrorResponse | undefined;
      let errorMessage = `HTTP Error ${response.status}`;

      try {
        errorData = (await response.json()) as ApiErrorResponse;
        if (errorData) {
          if (typeof errorData.detail === "string") {
            errorMessage = errorData.detail;
          } else if (
            Array.isArray(errorData.detail) &&
            errorData.detail.length > 0
          ) {
            errorMessage = errorData.detail.map((d) => d.msg).join(", ");
          } else if (errorData.error?.message) {
            errorMessage = errorData.error.message;
          } else if (errorData.message) {
            errorMessage = errorData.message;
          }
        }
      } catch {
        // Non-JSON error payload
      }

      if (response.status === 401 && errorMessage.startsWith("HTTP Error 401")) {
        errorMessage = "Unauthorized access or session expired.";
      }

      throw new ApiError(errorMessage, response.status, errorData);
    }

    if (response.status === 204) {
      return undefined as T;
    }

    return (await response.json()) as T;
  } catch (err: unknown) {
    if (err instanceof ApiError) {
      throw err;
    }
    if (err instanceof Error) {
      if (err.name === "AbortError") {
        throw new ApiError(
          "Request timed out. Please check that the backend server is running and responsive.",
          0
        );
      }
      if (err.name === "TypeError" || err.message.includes("fetch")) {
        throw new ApiError(
          "Unable to connect to the backend server. Please ensure the backend is running.",
          0
        );
      }
      throw new ApiError(err.message, 0);
    }
    throw new ApiError("An unexpected error occurred during request.", 0);
  }
}
