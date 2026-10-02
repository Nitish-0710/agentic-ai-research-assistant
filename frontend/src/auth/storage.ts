const TOKEN_KEY = "agentic_ai_auth_token";
const USER_EMAIL_KEY = "agentic_ai_user_email";

/**
 * Local storage abstraction for JWT token and user session persistence per Phase 11.1 §3.
 */
export const authStorage = {
  getToken(): string | null {
    try {
      return localStorage.getItem(TOKEN_KEY);
    } catch {
      return null;
    }
  },

  getUserEmail(): string | null {
    try {
      return localStorage.getItem(USER_EMAIL_KEY);
    } catch {
      return null;
    }
  },

  saveSession(token: string, email: string): void {
    try {
      localStorage.setItem(TOKEN_KEY, token);
      localStorage.setItem(USER_EMAIL_KEY, email);
    } catch {
      // Storage unavailable or disabled
    }
  },

  clearSession(): void {
    try {
      localStorage.removeItem(TOKEN_KEY);
      localStorage.removeItem(USER_EMAIL_KEY);
    } catch {
      // Storage unavailable or disabled
    }
  },
};
