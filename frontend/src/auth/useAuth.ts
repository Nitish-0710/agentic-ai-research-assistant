import { useContext } from "react";
import { AuthContext } from "./AuthContext";
import { AuthContextType } from "../types/auth";

/**
 * Custom React hook to consume authentication context safely.
 */
export function useAuth(): AuthContextType {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
