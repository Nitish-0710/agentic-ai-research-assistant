import React, { useState, useEffect, useCallback } from "react";
import { useAuth } from "../auth/useAuth";
import { useWorkspace } from "./useWorkspace";
import {
  CheckpointItem,
  WorkflowStateRead,
} from "../types/workflow";
import { AcademicWritingSection } from "../types/research";
import {
  createWorkflowApi,
  executeWorkflowApi,
  getWorkflowApi,
  listCheckpointsApi,
  restoreCheckpointApi,
} from "../api/workflows";
import { WorkflowContext } from "./WorkflowContext";

interface WorkflowProviderProps {
  children: React.ReactNode;
}

export const WorkflowProvider: React.FC<WorkflowProviderProps> = ({ children }) => {
  const { token, isAuthenticated } = useAuth();
  const { selectedWorkspace } = useWorkspace();

  const [activeWorkflow, setActiveWorkflow] = useState<WorkflowStateRead | null>(null);
  const [isExecuting, setIsExecuting] = useState<boolean>(false);
  const [isLoadingWorkflow, setIsLoadingWorkflow] = useState<boolean>(false);
  const [workflowError, setWorkflowError] = useState<string | null>(null);
  const [checkpoints, setCheckpoints] = useState<CheckpointItem[]>([]);

  const [editableWritingSections, setEditableWritingSections] = useState<
    AcademicWritingSection[]
  >([]);
  const [approvedItems, setApprovedItems] = useState<Record<string, boolean>>({});

  // Helper to get workspace workflow storage key
  const getWfKey = useCallback((workspaceId: string) => {
    return `agentic_ai_active_wf_${workspaceId}`;
  }, []);

  // Restore active workflow for selected workspace
  const loadWorkflow = useCallback(
    async (workflowId: string): Promise<void> => {
      if (!token) return;
      setIsLoadingWorkflow(true);
      setWorkflowError(null);

      try {
        const wfState = await getWorkflowApi(token, workflowId);
        setActiveWorkflow(wfState);

        // Fetch checkpoints
        try {
          const cpRes = await listCheckpointsApi(token, workflowId);
          setCheckpoints(cpRes.items || []);
        } catch {
          // Non-critical checkpoint list failure
        }
      } catch (err: unknown) {
        if (err instanceof Error) {
          setWorkflowError(err.message);
        } else {
          setWorkflowError("Failed to load workflow.");
        }
      } finally {
        setIsLoadingWorkflow(false);
      }
    },
    [token]
  );

  // When selected workspace changes, restore saved workflow if present
  useEffect(() => {
    let cancelled = false;

    const syncWorkflowState = async () => {
      await Promise.resolve();
      if (cancelled) return;

      if (!isAuthenticated || !token || !selectedWorkspace) {
        setActiveWorkflow(null);
        setCheckpoints([]);
        return;
      }

      let savedWfId: string | null;
      try {
        savedWfId = localStorage.getItem(getWfKey(selectedWorkspace.id));
      } catch {
        savedWfId = null;
      }

      if (savedWfId) {
        await loadWorkflow(savedWfId);
      } else if (!cancelled) {
        setActiveWorkflow(null);
        setCheckpoints([]);
      }
    };

    syncWorkflowState();

    return () => {
      cancelled = true;
    };
  }, [isAuthenticated, token, selectedWorkspace, getWfKey, loadWorkflow]);

  const createWorkflow = useCallback(
    async (
      goal: string,
      success_criteria?: string[]
    ): Promise<WorkflowStateRead> => {
      if (!token || !selectedWorkspace) {
        throw new Error("No active workspace selected or unauthenticated.");
      }

      setIsExecuting(true);
      setWorkflowError(null);

      try {
        const state = await createWorkflowApi(token, {
          workspace_id: selectedWorkspace.id,
          goal,
          success_criteria,
        });

        setActiveWorkflow(state);
        try {
          localStorage.setItem(getWfKey(selectedWorkspace.id), state.workflow_id);
        } catch {
          // Storage unavailable
        }

        // Fetch checkpoints for new workflow
        try {
          const cpRes = await listCheckpointsApi(token, state.workflow_id);
          setCheckpoints(cpRes.items || []);
        } catch {
          // Non-critical
        }

        return state;
      } catch (err: unknown) {
        let msg = "Failed to create research workflow.";
        if (err instanceof Error) {
          msg = err.message;
        }
        setWorkflowError(msg);
        throw new Error(msg, { cause: err });
      } finally {
        setIsExecuting(false);
      }
    },
    [token, selectedWorkspace, getWfKey]
  );

  const executeWorkflow = useCallback(
    async (
      max_iterations?: number,
      workflowId?: string
    ): Promise<WorkflowStateRead> => {
      const targetId = workflowId || activeWorkflow?.workflow_id;
      if (!token || !targetId) {
        throw new Error("No active workflow to execute.");
      }

      setIsExecuting(true);
      setWorkflowError(null);

      try {
        const state = await executeWorkflowApi(token, targetId, {
          max_iterations,
        });

        setActiveWorkflow(state);

        // Refresh checkpoints
        try {
          const cpRes = await listCheckpointsApi(token, state.workflow_id);
          setCheckpoints(cpRes.items || []);
        } catch {
          // Non-critical
        }

        return state;
      } catch (err: unknown) {
        let msg = "Failed to execute research workflow.";
        if (err instanceof Error) {
          msg = err.message;
        }
        setWorkflowError(msg);
        throw new Error(msg, { cause: err });
      } finally {
        setIsExecuting(false);
      }
    },
    [token, activeWorkflow]
  );

  const fetchCheckpoints = useCallback(async (): Promise<void> => {
    if (!token || !activeWorkflow) return;
    try {
      const cpRes = await listCheckpointsApi(token, activeWorkflow.workflow_id);
      setCheckpoints(cpRes.items || []);
    } catch (err: unknown) {
      if (err instanceof Error) {
        setWorkflowError(err.message);
      }
    }
  }, [token, activeWorkflow]);

  const restoreCheckpoint = useCallback(
    async (iteration?: number): Promise<WorkflowStateRead> => {
      if (!token || !activeWorkflow) {
        throw new Error("No active workflow to restore.");
      }

      setIsExecuting(true);
      setWorkflowError(null);

      try {
        const state = await restoreCheckpointApi(
          token,
          activeWorkflow.workflow_id,
          { iteration }
        );

        setActiveWorkflow(state);

        // Refresh checkpoints
        try {
          const cpRes = await listCheckpointsApi(token, state.workflow_id);
          setCheckpoints(cpRes.items || []);
        } catch {
          // Non-critical
        }

        return state;
      } catch (err: unknown) {
        let msg = "Failed to restore workflow checkpoint.";
        if (err instanceof Error) {
          msg = err.message;
        }
        setWorkflowError(msg);
        throw new Error(msg, { cause: err });
      } finally {
        setIsExecuting(false);
      }
    },
    [token, activeWorkflow]
  );

  const updateWritingSection = useCallback((id: string, content: string) => {
    setEditableWritingSections((prev) => {
      const existing = prev.find((section) => section.id === id);

      if (existing) {
        return prev.map((section) =>
          section.id === id ? { ...section, content } : section
        );
      }

      return [...prev, { id, title: "Academic Manuscript Section", content, citations: [] }];
    });

    setActiveWorkflow((prev) => {
      if (!prev) return prev;

      return {
        ...prev,
        agent_results: prev.agent_results.map((result) => {
          if (result.execution_id !== id) return result;

          return {
            ...result,
            result:
              result.result && typeof result.result === "object"
                ? {
                    ...result.result,
                    content,
                  }
                : {
                    content,
                  },
          };
        }),
      };
    });
  }, []);

  const toggleItemApproval = useCallback((id: string) => {
    setApprovedItems((prev) => ({
      ...prev,
      [id]: !prev[id],
    }));
  }, []);

  const clearWorkflowError = useCallback(() => {
    setWorkflowError(null);
  }, []);

  const clearActiveWorkflow = useCallback(() => {
    setActiveWorkflow(null);
    setCheckpoints([]);
    setWorkflowError(null);

    if (selectedWorkspace) {
      try {
        localStorage.removeItem(getWfKey(selectedWorkspace.id));
      } catch {
        // Storage unavailable
      }
    }
  }, [selectedWorkspace, getWfKey]);

  return (
    <WorkflowContext.Provider
      value={{
        activeWorkflow,
        isExecuting,
        isLoadingWorkflow,
        workflowError,
        checkpoints,
        editableWritingSections,
        approvedItems,
        createWorkflow,
        executeWorkflow,
        fetchCheckpoints,
        restoreCheckpoint,
        updateWritingSection,
        toggleItemApproval,
        clearWorkflowError,
        clearActiveWorkflow,
      }}
    >
      {children}
    </WorkflowContext.Provider>
  );
};
