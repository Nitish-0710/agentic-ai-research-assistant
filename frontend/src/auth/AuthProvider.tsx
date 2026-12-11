import React, { useState, useCallback, useEffect } from "react";
import { SESSION_EXPIRED_EVENT } from "../api/client";
import { AuthContextType, LoginRequest } from "../types/auth";
import { loginApi } from "../api/auth";
import { authStorage } from "./storage";
import { AuthContext } from "./AuthContext";

interface AuthProviderProps {
  children: React.ReactNode;
}

export const AuthProvider: React.FC<AuthProviderProps> = ({ children }) => {
  const [token, setToken] = useState<string | null>(() => authStorage.getToken());
  const [userEmail, setUserEmail] = useState<string | null>(() => authStorage.getUserEmail());
  const [isAuthenticated, setIsAuthenticated] = useState<boolean>(() => Boolean(authStorage.getToken()));
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const login = useCallback(async (credentials: LoginRequest): Promise<void> => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await loginApi(credentials);
      setToken(response.access_token);
      setUserEmail(credentials.email);
      setIsAuthenticated(true);
      authStorage.saveSession(response.access_token, credentials.email);
    } catch (err: unknown) {
      setIsAuthenticated(false);
      setToken(null);
      setUserEmail(null);
      authStorage.clearSession();
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Authentication failed. Please try again.");
      }
      throw err;
    } finally {
      setIsLoading(false);
    }
  }, []);

  const logout = useCallback(() => {
    setToken(null);
    setUserEmail(null);
    setIsAuthenticated(false);
    setError(null);
    authStorage.clearSession();
  }, []);

  // back to the sign-in page when the saved token stops working
  useEffect(() => {
    window.addEventListener(SESSION_EXPIRED_EVENT, logout);
    return () => window.removeEventListener(SESSION_EXPIRED_EVENT, logout);
  }, [logout]);

  const clearError = useCallback(() => {
    setError(null);
  }, []);

  const contextValue: AuthContextType = {
    token,
    userEmail,
    isAuthenticated,
    isLoading,
    error,
    login,
    logout,
    clearError,
  };

  return (
    <AuthContext.Provider value={contextValue}>
      {children}
    </AuthContext.Provider>
  );
};
