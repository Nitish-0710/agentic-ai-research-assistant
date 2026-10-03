import React, { useState, useEffect, useCallback } from "react";
import {
  Workspace,
  WorkspaceCreateRequest,
} from "../types/workspace";
import {
  listWorkspacesApi,
  createWorkspaceApi,
  deleteWorkspaceApi,
} from "../api/workspaces";
import { useAuth } from "../auth/useAuth";
import { WorkspaceContext } from "./WorkspaceContext";

const SELECTED_WS_KEY = "agentic_ai_selected_workspace_id";

interface WorkspaceProviderProps {
  children: React.ReactNode;
}

export const WorkspaceProvider: React.FC<WorkspaceProviderProps> = ({ children }) => {
  const { token, isAuthenticated } = useAuth();

  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [selectedWorkspace, setSelectedWorkspace] = useState<Workspace | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const [isCreateModalOpen, setIsCreateModalOpen] = useState<boolean>(false);
  const [isDeleteModalOpen, setIsDeleteModalOpen] = useState<boolean>(false);
  const [workspaceToDelete, setWorkspaceToDelete] = useState<Workspace | null>(null);

  const selectWorkspace = useCallback((workspace: Workspace | null) => {
    setSelectedWorkspace(workspace);
    try {
      if (workspace) {
        localStorage.setItem(SELECTED_WS_KEY, workspace.id);
      } else {
        localStorage.removeItem(SELECTED_WS_KEY);
      }
    } catch {
      // Storage unavailable
    }
  }, []);

  const fetchWorkspaces = useCallback(async (): Promise<void> => {
    if (!token || !isAuthenticated) {
      setWorkspaces([]);
      setSelectedWorkspace(null);
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const response = await listWorkspacesApi(token);
      const items = response.items || [];
      setWorkspaces(items);

      // Restore selected workspace from storage or pick first available
      let savedId: string | null = null;
      try {
        savedId = localStorage.getItem(SELECTED_WS_KEY);
      } catch {
        savedId = null;
      }

      if (items.length > 0) {
        const found = savedId ? items.find((w) => w.id === savedId) : null;
        if (found) {
          setSelectedWorkspace(found);
        } else {
          setSelectedWorkspace(items[0]);
          try {
            localStorage.setItem(SELECTED_WS_KEY, items[0].id);
          } catch {
            // Storage unavailable
          }
        }
      } else {
        setSelectedWorkspace(null);
        try {
          localStorage.removeItem(SELECTED_WS_KEY);
        } catch {
          // Storage unavailable
        }
      }
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Failed to load research workspaces.");
      }
    } finally {
      setIsLoading(false);
    }
  }, [token, isAuthenticated]);

  useEffect(() => {
    if (isAuthenticated && token) {
      const loadWorkspaces = async () => {
        await fetchWorkspaces();
      };

      void loadWorkspaces();
      return;
    }

    const resetWorkspaceState = () => {
      setWorkspaces([]);
      setSelectedWorkspace(null);
    };

    queueMicrotask(resetWorkspaceState);
  }, [isAuthenticated, token, fetchWorkspaces]);

  const createWorkspace = useCallback(
    async (data: WorkspaceCreateRequest): Promise<Workspace> => {
      if (!token) {
        throw new Error("User is not authenticated.");
      }

      setIsSubmitting(true);
      setError(null);

      try {
        const newWs = await createWorkspaceApi(token, data);
        setIsCreateModalOpen(false);

        // Fetch updated list and auto-select new workspace
        const response = await listWorkspacesApi(token);
        const updatedList = response.items || [];
        setWorkspaces(updatedList);

        const created = updatedList.find((w) => w.id === newWs.id) || newWs;
        selectWorkspace(created);

        return created;
      } catch (err: unknown) {
        let msg = "Failed to create research workspace.";
        if (err instanceof Error) {
          msg = err.message;
        }
        setError(msg);
        throw new Error(msg, { cause: err });
      } finally {
        setIsSubmitting(false);
      }
    },
    [token, selectWorkspace]
  );

  const deleteWorkspace = useCallback(
    async (workspaceId: string): Promise<void> => {
      if (!token) {
        throw new Error("User is not authenticated.");
      }

      setIsSubmitting(true);
      setError(null);

      try {
        await deleteWorkspaceApi(token, workspaceId);

        setIsDeleteModalOpen(false);
        setWorkspaceToDelete(null);

        // Refresh list
        const response = await listWorkspacesApi(token);
        const updatedList = response.items || [];
        setWorkspaces(updatedList);

        // If deleted workspace was selected, re-select
        if (selectedWorkspace && selectedWorkspace.id === workspaceId) {
          if (updatedList.length > 0) {
            selectWorkspace(updatedList[0]);
          } else {
            selectWorkspace(null);
          }
        }
      } catch (err: unknown) {
        let msg = "Failed to delete workspace.";
        if (err instanceof Error) {
          msg = err.message;
        }
        setError(msg);
        throw new Error(msg, { cause: err });
      } finally {
        setIsSubmitting(false);
      }
    },
    [token, selectedWorkspace, selectWorkspace]
  );

  const openCreateModal = useCallback(() => {
    setError(null);
    setIsCreateModalOpen(true);
  }, []);

  const closeCreateModal = useCallback(() => {
    setIsCreateModalOpen(false);
  }, []);

  const promptDeleteWorkspace = useCallback((workspace: Workspace) => {
    setError(null);
    setWorkspaceToDelete(workspace);
    setIsDeleteModalOpen(true);
  }, []);

  const cancelDeleteWorkspace = useCallback(() => {
    setIsDeleteModalOpen(false);
    setWorkspaceToDelete(null);
  }, []);

  const clearWorkspaceError = useCallback(() => {
    setError(null);
  }, []);

  return (
    <WorkspaceContext.Provider
      value={{
        workspaces,
        selectedWorkspace,
        isLoading,
        isSubmitting,
        error,
        isCreateModalOpen,
        isDeleteModalOpen,
        workspaceToDelete,
        fetchWorkspaces,
        selectWorkspace,
        createWorkspace,
        deleteWorkspace,
        openCreateModal,
        closeCreateModal,
        promptDeleteWorkspace,
        cancelDeleteWorkspace,
        clearWorkspaceError,
      }}
    >
      {children}
    </WorkspaceContext.Provider>
  );
};
