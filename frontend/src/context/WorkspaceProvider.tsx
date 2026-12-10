import React, { useState, useEffect, useCallback } from "react";
import {
  Workspace,
  WorkspaceCreateRequest,
  FileTreeItem,
  FileContentRead,
  ToastItem,
} from "../types/workspace";
import {
  listWorkspacesApi,
  createWorkspaceApi,
  deleteWorkspaceApi,
  fetchFileTreeApi,
  readFileContentApi,
  writeFileContentApi,
  createFileOrDirApi,
  renameFileOrDirApi,
  deleteFileOrDirApi,
} from "../api/workspaces";
import { useAuth } from "../auth/useAuth";
import { WorkspaceContext } from "./WorkspaceContext";
import {
  isTauriRuntime,
  getWorkspaceNameFromPath,
  arePathsEqual,
} from "../utils/workspacePath";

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

  // Filesystem state (Phase 12.1A & Opened Files Tabs)
  const [fileTree, setFileTree] = useState<FileTreeItem[]>([]);
  const [isFileTreeLoading, setIsFileTreeLoading] = useState<boolean>(false);
  const [activeFile, setActiveFile] = useState<FileContentRead | null>(null);
  const [openFiles, setOpenFiles] = useState<FileContentRead[]>([]);
  const [draftContents, setDraftContents] = useState<Record<string, string>>({});
  const [isSavingFile, setIsSavingFile] = useState<boolean>(false);

  // Notification Toasts (Phase 12.1A UX)
  const [toasts, setToasts] = useState<ToastItem[]>([]);

  const removeToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const notify = useCallback(
    (message: string, type: "success" | "error" | "info" = "success") => {
      const id = String(Date.now() + Math.random());
      const newToast: ToastItem = { id, message, type };
      setToasts((prev) => [...prev, newToast]);

      if (type === "success" || type === "info") {
        setTimeout(() => {
          removeToast(id);
        }, 3500);
      }
    },
    [removeToast]
  );

  const selectWorkspace = useCallback((workspace: Workspace | null) => {
    setSelectedWorkspace((prev) => {
      // If re-selecting the exact same workspace, do not discard open tabs or drafts
      if (prev?.id === workspace?.id) {
        return prev;
      }
      setActiveFile(null);
      setOpenFiles([]);
      setDraftContents({});
      return workspace;
    });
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
      setFileTree([]);
      setActiveFile(null);
      setOpenFiles([]);
      setDraftContents({});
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
        const target = found || items[0];
        setSelectedWorkspace((prev) => {
          // Preserve workspace object identity if ID hasn't changed
          if (prev && prev.id === target.id) {
            return prev;
          }
          return target;
        });
        try {
          localStorage.setItem(SELECTED_WS_KEY, target.id);
        } catch {
          // Storage unavailable
        }
      } else {
        setSelectedWorkspace(null);
        setFileTree([]);
        setActiveFile(null);
        setOpenFiles([]);
        setDraftContents({});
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

  const fetchFileTree = useCallback(
    async (subpath: string = "", recursive: boolean = true): Promise<FileTreeItem[]> => {
      if (!token || !selectedWorkspace) {
        setFileTree([]);
        return [];
      }

      setIsFileTreeLoading(true);
      try {
        const items = await fetchFileTreeApi(token, selectedWorkspace.id, subpath, recursive);
        setFileTree(items);
        return items;
      } catch (err: unknown) {
        let msg = "Failed to load workspace file tree.";
        if (err instanceof Error) msg = err.message;
        setError(msg);
        return [];
      } finally {
        setIsFileTreeLoading(false);
      }
    },
    [token, selectedWorkspace]
  );

  const selectedWorkspaceId = selectedWorkspace?.id;

  // When selected workspace ID changes, automatically fetch file tree
  useEffect(() => {
    let isMounted = true;

    if (selectedWorkspaceId && token) {
      queueMicrotask(async () => {
        if (isMounted) {
          await fetchFileTree();
        }
      });
    } else if (!selectedWorkspaceId) {
      queueMicrotask(() => {
        if (isMounted) {
          setFileTree([]);
          setActiveFile(null);
          setOpenFiles([]);
          setDraftContents({});
        }
      });
    }

    return () => {
      isMounted = false;
    };
  }, [selectedWorkspaceId, token, fetchFileTree]);

  const openFile = useCallback(
    async (relativePath: string): Promise<FileContentRead> => {
      if (!token || !selectedWorkspace) {
        throw new Error("No active workspace selected.");
      }
      try {
        const fileContent = await readFileContentApi(token, selectedWorkspace.id, relativePath);
        setActiveFile(fileContent);
        setOpenFiles((prev) => {
          const idx = prev.findIndex((f) => f.relative_path === relativePath);
          if (idx >= 0) {
            const copy = [...prev];
            copy[idx] = fileContent;
            return copy;
          }
          return [...prev, fileContent];
        });
        return fileContent;
      } catch (err: unknown) {
        let msg = `Failed to open file '${relativePath}'.`;
        if (err instanceof Error) msg = err.message;
        setError(msg);
        notify(msg, "error");
        throw new Error(msg, { cause: err });
      }
    },
    [token, selectedWorkspace, notify]
  );

  const updateDraft = useCallback((relativePath: string, content: string) => {
    setDraftContents((prev) => ({
      ...prev,
      [relativePath]: content,
    }));
  }, []);

  const discardDraft = useCallback((relativePath: string) => {
    setDraftContents((prev) => {
      if (prev[relativePath] === undefined) return prev;
      const next = { ...prev };
      delete next[relativePath];
      return next;
    });
  }, []);

  const saveFile = useCallback(
    async (relativePath: string, content: string): Promise<FileContentRead> => {
      if (!token || !selectedWorkspace) {
        throw new Error("No active workspace selected.");
      }
      if (!relativePath) {
        throw new Error("No file path specified to save.");
      }
      setIsSavingFile(true);
      try {
        const updated = await writeFileContentApi(
          token,
          selectedWorkspace.id,
          relativePath,
          content
        );
        // Only update activeFile if activeFile matches the saved file path (prevent tab focus jump)
        setActiveFile((currentActive) => {
          if (!currentActive || currentActive.relative_path === updated.relative_path) {
            return updated;
          }
          return currentActive;
        });
        setOpenFiles((prev) => {
          const exists = prev.some((f) => f.relative_path === updated.relative_path);
          if (exists) {
            return prev.map((f) => (f.relative_path === updated.relative_path ? updated : f));
          }
          return [...prev, updated];
        });
        // Prune draft buffer for this file ONLY if user didn't make newer edits while save was in-flight
        setDraftContents((prev) => {
          if (prev[relativePath] === content) {
            const next = { ...prev };
            delete next[relativePath];
            return next;
          }
          return prev;
        });
        notify(`Saved '${relativePath}'`, "success");
        // Refresh file tree to update file sizes and modification times
        void fetchFileTree();
        return updated;
      } catch (err: unknown) {
        let msg = `Failed to save file '${relativePath}'.`;
        if (err instanceof Error) msg = err.message;
        setError(msg);
        notify(msg, "error");
        throw new Error(msg, { cause: err });
      } finally {
        setIsSavingFile(false);
      }
    },
    [token, selectedWorkspace, fetchFileTree, notify]
  );

  const saveActiveFile = useCallback(
    async (content: string, relativePath?: string): Promise<FileContentRead> => {
      const targetPath = relativePath || activeFile?.relative_path;
      if (!targetPath) {
        throw new Error("No active file is open to save.");
      }
      return saveFile(targetPath, content);
    },
    [activeFile, saveFile]
  );

  const createWorkspaceFileOrFolder = useCallback(
    async (relativePath: string, isDir: boolean = false, content: string = ""): Promise<FileTreeItem> => {
      if (!token || !selectedWorkspace) {
        throw new Error("No active workspace selected.");
      }
      try {
        const created = await createFileOrDirApi(
          token,
          selectedWorkspace.id,
          relativePath,
          isDir,
          content
        );
        notify(`${isDir ? "Folder" : "File"} '${relativePath}' created`, "success");
        // Refresh tree to reflect new file or folder asynchronously
        void fetchFileTree();
        return created;
      } catch (err: unknown) {
        let msg = `Failed to create '${relativePath}'.`;
        if (err instanceof Error) msg = err.message;
        setError(msg);
        notify(msg, "error");
        throw new Error(msg, { cause: err });
      }
    },
    [token, selectedWorkspace, fetchFileTree, notify]
  );

  const renameWorkspaceFileOrFolder = useCallback(
    async (oldPath: string, newPath: string): Promise<FileTreeItem> => {
      if (!token || !selectedWorkspace) {
        throw new Error("No active workspace selected.");
      }
      try {
        const renamed = await renameFileOrDirApi(
          token,
          selectedWorkspace.id,
          oldPath,
          newPath
        );
        setOpenFiles((prev) =>
          prev.map((f) => {
            if (f.relative_path === oldPath) return { ...f, relative_path: newPath };
            if (f.relative_path.startsWith(`${oldPath}/`)) {
              return { ...f, relative_path: `${newPath}${f.relative_path.slice(oldPath.length)}` };
            }
            return f;
          })
        );
        setDraftContents((prev) => {
          const next: Record<string, string> = {};
          for (const [key, val] of Object.entries(prev)) {
            if (key === oldPath) {
              next[newPath] = val;
            } else if (key.startsWith(`${oldPath}/`)) {
              next[`${newPath}${key.slice(oldPath.length)}`] = val;
            } else {
              next[key] = val;
            }
          }
          return next;
        });
        if (activeFile) {
          if (activeFile.relative_path === oldPath) {
            setActiveFile((prev) => (prev ? { ...prev, relative_path: newPath } : null));
          } else if (activeFile.relative_path.startsWith(`${oldPath}/`)) {
            setActiveFile((prev) =>
              prev ? { ...prev, relative_path: `${newPath}${prev.relative_path.slice(oldPath.length)}` } : null
            );
          }
        }
        notify(`Renamed to '${newPath}'`, "success");
        void fetchFileTree();
        return renamed;
      } catch (err: unknown) {
        let msg = `Failed to rename '${oldPath}' to '${newPath}'.`;
        if (err instanceof Error) msg = err.message;
        setError(msg);
        notify(msg, "error");
        throw new Error(msg, { cause: err });
      }
    },
    [token, selectedWorkspace, activeFile, fetchFileTree, notify]
  );

  const deleteWorkspaceFileOrFolder = useCallback(
    async (relativePath: string): Promise<void> => {
      if (!token || !selectedWorkspace) {
        throw new Error("No active workspace selected.");
      }
      try {
        await deleteFileOrDirApi(token, selectedWorkspace.id, relativePath);
        setOpenFiles((prev) =>
          prev.filter(
            (f) => f.relative_path !== relativePath && !f.relative_path.startsWith(`${relativePath}/`)
          )
        );
        setDraftContents((prev) => {
          const next = { ...prev };
          delete next[relativePath];
          for (const key of Object.keys(next)) {
            if (key.startsWith(`${relativePath}/`)) {
              delete next[key];
            }
          }
          return next;
        });
        if (
          activeFile &&
          (activeFile.relative_path === relativePath || activeFile.relative_path.startsWith(`${relativePath}/`))
        ) {
          setActiveFile(null);
        }
        notify(`Deleted '${relativePath}'`, "success");
        void fetchFileTree();
      } catch (err: unknown) {
        let msg = `Failed to delete '${relativePath}'.`;
        if (err instanceof Error) msg = err.message;
        setError(msg);
        notify(msg, "error");
        throw new Error(msg, { cause: err });
      }
    },
    [token, selectedWorkspace, activeFile, fetchFileTree, notify]
  );

  const closeFile = useCallback(
    (relativePath: string) => {
      setOpenFiles((prev) => {
        const nextOpen = prev.filter((f) => f.relative_path !== relativePath);
        setActiveFile((currentActive) => {
          if (currentActive && currentActive.relative_path === relativePath) {
            return nextOpen.length > 0 ? nextOpen[nextOpen.length - 1] : null;
          }
          return currentActive;
        });
        return nextOpen;
      });
      setDraftContents((prev) => {
        if (prev[relativePath] === undefined) return prev;
        const next = { ...prev };
        delete next[relativePath];
        return next;
      });
    },
    []
  );

  const closeActiveFile = useCallback(() => {
    if (activeFile) {
      closeFile(activeFile.relative_path);
    }
  }, [activeFile, closeFile]);

  useEffect(() => {
    let isMounted = true;

    if (isAuthenticated && token) {
      queueMicrotask(async () => {
        if (isMounted) {
          await fetchWorkspaces();
        }
      });
      return () => {
        isMounted = false;
      };
    }

    queueMicrotask(() => {
      if (isMounted) {
        setWorkspaces([]);
        setSelectedWorkspace(null);
        setFileTree([]);
        setActiveFile(null);
      }
    });

    return () => {
      isMounted = false;
    };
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

        // Recover reliably if backend reports directory is already registered (e.g. stale client list)
        if (msg.toLowerCase().includes("already exists for directory")) {
          try {
            const response = await listWorkspacesApi(token);
            const updatedList = response.items || [];
            setWorkspaces(updatedList);
            const existing = updatedList.find((w) => arePathsEqual(w.root_path, data.root_path));
            if (existing) {
              selectWorkspace(existing);
              setIsCreateModalOpen(false);
              notify(`Opened existing workspace "${existing.name}".`, "info");
              return existing;
            }
          } catch {
            // Fall through to standard error handling if recovery fails
          }
        }

        setError(msg);
        throw new Error(msg, { cause: err });
      } finally {
        setIsSubmitting(false);
      }
    },
    [token, selectWorkspace, notify]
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

  const openCreateModal = useCallback(async () => {
    setError(null);
    if (isSubmitting) {
      return;
    }

    if (isTauriRuntime()) {
      try {
        const { open } = await import("@tauri-apps/plugin-dialog");
        const selected = await open({
          directory: true,
          multiple: false,
          title: "Select Research Workspace Folder",
        });

        if (!selected) {
          // User cancelled selection without choosing a folder
          return;
        }

        const selectedPath = Array.isArray(selected) ? selected[0] : selected;
        if (!selectedPath || typeof selectedPath !== "string") {
          return;
        }

        // Check whether the selected directory already matches a registered workspace
        const existingWorkspace = workspaces.find((ws) =>
          arePathsEqual(ws.root_path, selectedPath)
        );

        if (existingWorkspace) {
          selectWorkspace(existingWorkspace);
          setIsCreateModalOpen(false);
          notify(`Opened existing workspace "${existingWorkspace.name}".`, "info");
          return;
        }

        const derivedName = getWorkspaceNameFromPath(selectedPath);
        await createWorkspace({
          name: derivedName,
          root_path: selectedPath,
        });
      } catch (err: unknown) {
        let msg = "Failed to open folder picker or register workspace.";
        if (err instanceof Error) {
          msg = err.message;
        }
        setError(msg);
      }
      return;
    }

    setIsCreateModalOpen(true);
  }, [isSubmitting, workspaces, selectWorkspace, createWorkspace, notify]);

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
        fileTree,
        isFileTreeLoading,
        activeFile,
        openFiles,
        draftContents,
        isSavingFile,
        toasts,
        notify,
        removeToast,
        fetchWorkspaces,
        selectWorkspace,
        createWorkspace,
        deleteWorkspace,
        openCreateModal,
        closeCreateModal,
        promptDeleteWorkspace,
        cancelDeleteWorkspace,
        clearWorkspaceError,
        fetchFileTree,
        openFile,
        saveActiveFile,
        saveFile,
        updateDraft,
        discardDraft,
        createWorkspaceFileOrFolder,
        renameWorkspaceFileOrFolder,
        deleteWorkspaceFileOrFolder,
        closeActiveFile,
        closeFile,
      }}
    >
      {children}
    </WorkspaceContext.Provider>
  );
};

