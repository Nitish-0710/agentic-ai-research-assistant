import { useContext } from "react";
import { WorkspaceContext } from "./WorkspaceContext";
import { WorkspaceContextType } from "../types/workspace";

/**
 * Custom React hook to consume workspace management context.
 */
export function useWorkspace(): WorkspaceContextType {
  const context = useContext(WorkspaceContext);
  if (!context) {
    throw new Error("useWorkspace must be used within a WorkspaceProvider");
  }
  return context;
}
