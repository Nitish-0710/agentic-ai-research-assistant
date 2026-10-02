/**
 * Centralized API configuration per Phase 11.1 requirements.
 * Reuses Vite environment variable VITE_API_BASE_URL with localhost fallback.
 */
export const API_BASE_URL: string =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) ||
  "http://localhost:8000";
