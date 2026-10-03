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

export interface WorkspaceContextType {
  workspaces: Workspace[];
  selectedWorkspace: Workspace | null;
  isLoading: boolean;
  isSubmitting: boolean;
  error: string | null;
  isCreateModalOpen: boolean;
  isDeleteModalOpen: boolean;
  workspaceToDelete: Workspace | null;

  fetchWorkspaces: () => Promise<void>;
  selectWorkspace: (workspace: Workspace | null) => void;
  createWorkspace: (data: WorkspaceCreateRequest) => Promise<Workspace>;
  deleteWorkspace: (workspaceId: string) => Promise<void>;
  openCreateModal: () => void;
  closeCreateModal: () => void;
  promptDeleteWorkspace: (workspace: Workspace) => void;
  cancelDeleteWorkspace: () => void;
  clearWorkspaceError: () => void;
}
