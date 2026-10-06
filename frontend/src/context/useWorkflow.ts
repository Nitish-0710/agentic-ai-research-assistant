import { useContext } from "react";
import { WorkflowContext, WorkflowContextType } from "./WorkflowContext";

/**
 * Custom React hook to consume research workflow and agent runtime context.
 */
export function useWorkflow(): WorkflowContextType {
  const context = useContext(WorkflowContext);
  if (!context) {
    throw new Error("useWorkflow must be used within a WorkflowProvider");
  }
  return context;
}
