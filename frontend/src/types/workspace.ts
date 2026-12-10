export interface Workspace {
  id: string;
  name: string;
  root_path: string;
  status: string;
  created_at: string;
  updated_at: string;
  owner_id?: string | null;
}

export interface WorkspaceCreateRequest {
  name: string;
  root_path: string;
  status?: string;
}

export interface WorkspaceListResponse {
  items: Workspace[];
}

export interface FileTreeItem {
  name: string;
  relative_path: string;
  is_dir: boolean;
  is_file: boolean;
  size: number;
  modified_at: number;
  extension: string;
  children?: FileTreeItem[] | null;
}

export interface FileContentRead {
  relative_path: string;
  content: string;
  size: number;
  modified_at: number;
}

export interface FileWriteRequest {
  relative_path: string;
  content: string;
}

export interface FileCreateRequest {
  relative_path: string;
  is_dir?: boolean;
  content?: string;
}

export interface FileRenameRequest {
  old_path: string;
  new_path: string;
}

export interface FileDeleteResponse {
  success: boolean;
  message: string;
  deleted_path: string;
}

export interface ToastItem {
  id: string;
  message: string;
  type: "success" | "error" | "info";
}

export interface WorkspaceContextType {
  workspaces: Workspace[];
  selectedWorkspace: Workspace | null;
  isLoading: boolean;
  isSubmitting: boolean;
  error: string | null;
  isCreateModalOpen: boolean;
  isDeleteModalOpen: boolean;
  workspaceToDelete: Workspace | null;

  // Real Filesystem State (Phase 12.1A & Opened Files Tabs)
  fileTree: FileTreeItem[];
  isFileTreeLoading: boolean;
  activeFile: FileContentRead | null;
  openFiles: FileContentRead[];
  draftContents: Record<string, string>;
  isSavingFile: boolean;

  // Notification Toasts
  toasts: ToastItem[];
  notify: (message: string, type?: "success" | "error" | "info") => void;
  removeToast: (id: string) => void;

  fetchWorkspaces: () => Promise<void>;
  selectWorkspace: (workspace: Workspace | null) => void;
  createWorkspace: (data: WorkspaceCreateRequest) => Promise<Workspace>;
  deleteWorkspace: (workspaceId: string) => Promise<void>;
  openCreateModal: () => void | Promise<void>;
  closeCreateModal: () => void;
  promptDeleteWorkspace: (workspace: Workspace) => void;
  cancelDeleteWorkspace: () => void;
  clearWorkspaceError: () => void;

  // Real Filesystem Action Methods
  fetchFileTree: (subpath?: string, recursive?: boolean) => Promise<FileTreeItem[]>;
  openFile: (relativePath: string) => Promise<FileContentRead>;
  saveActiveFile: (content: string, relativePath?: string) => Promise<FileContentRead>;
  saveFile: (relativePath: string, content: string) => Promise<FileContentRead>;
  updateDraft: (relativePath: string, content: string) => void;
  discardDraft: (relativePath: string) => void;
  createWorkspaceFileOrFolder: (relativePath: string, isDir?: boolean, content?: string) => Promise<FileTreeItem>;
  renameWorkspaceFileOrFolder: (oldPath: string, newPath: string) => Promise<FileTreeItem>;
  deleteWorkspaceFileOrFolder: (relativePath: string) => Promise<void>;
  closeActiveFile: () => void;
  closeFile: (relativePath: string) => void;
}

