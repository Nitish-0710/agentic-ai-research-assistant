import { API_BASE_URL } from "./config";

type FetchOptions = Parameters<typeof fetch>[1] & {
  /** Abort the request after this long. Defaults to 15 seconds. */
  timeoutMs?: number;
};

const DEFAULT_TIMEOUT_MS = 15_000;

export interface ApiErrorResponse {
  detail?: string | Array<{ msg: string }>;
  error?: {
    code?: string;
    message?: string;
  };
  message?: string;
}

/** Sent when the saved sign-in is no longer accepted by the backend. */
export const SESSION_EXPIRED_EVENT = "auth:expired";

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
  const { timeoutMs = DEFAULT_TIMEOUT_MS, ...init } = options;
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(init.headers as Record<string, string> | undefined),
  };

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(url, {
      ...init,
      headers,
      signal: controller.signal,
    });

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

      // a wrong password on the sign-in pages is not an expired session
      if (
        response.status === 401 &&
        headers.Authorization &&
        !endpoint.includes("/auth/")
      ) {
        window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT));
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
  } finally {
    clearTimeout(timeoutId);
  }
}
