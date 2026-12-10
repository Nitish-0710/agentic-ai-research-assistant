import React, { useState } from "react";
import { useWorkspace } from "../../context/useWorkspace";
import { WorkbenchViewType } from "./TopMenuBar";
import { LoadingSpinner } from "../LoadingSpinner";
import { FileTreeItem } from "../../types/workspace";
import {
  IconFolder,
  IconFolderOpen,
  IconFile,
  IconFileText,
  IconPlus,
  IconRefresh,
  IconTrash,
  IconEdit,
  IconChevronRight,
  IconChevronDown,
  IconChevronLeft,
  IconClose,
  IconEye,
  IconEyeOff,
} from "../icons/SvgIcons";

interface WorkspaceExplorerProps {
  isOpen: boolean;
  onToggle: () => void;
  activeView?: WorkbenchViewType;
  onSelectView: (view: WorkbenchViewType) => void;
}

interface InlineCreateState {
  isDir: boolean;
  parentPath: string;
}

interface RenameModalState {
  isOpen: boolean;
  oldPath: string;
  currentName: string;
}

interface DeleteModalState {
  isOpen: boolean;
  path: string;
  isDir: boolean;
}

const HIDDEN_PATTERNS = new Set([
  ".git",
  ".venv",
  "venv",
  ".pytest_cache",
  ".ruff_cache",
  "__pycache__",
  "node_modules",
  ".idea",
  ".vscode",
  ".obsidian",
  "target",
  "dist",
  "build",
]);

export const WorkspaceExplorer: React.FC<WorkspaceExplorerProps> = ({
  isOpen,
  onToggle,
  onSelectView,
}) => {
  const {
    selectedWorkspace,
    openCreateModal,
    fetchWorkspaces,
    fileTree,
    isFileTreeLoading,
    activeFile,
    fetchFileTree,
    openFile,
    createWorkspaceFileOrFolder,
    renameWorkspaceFileOrFolder,
    deleteWorkspaceFileOrFolder,
  } = useWorkspace();

  const [isRootExpanded, setIsRootExpanded] = useState(true);
  const [expandedFolders, setExpandedFolders] = useState<Record<string, boolean>>({});
  const [showHiddenItems, setShowHiddenItems] = useState(false);

  // Inline creation state
  const [inlineCreate, setInlineCreate] = useState<InlineCreateState | null>(null);
  const [inlineName, setInlineName] = useState("");
  const [inlineError, setInlineError] = useState<string | null>(null);

  // Modals state for rename & delete operations
  const [renameModal, setRenameModal] = useState<RenameModalState>({
    isOpen: false,
    oldPath: "",
    currentName: "",
  });
  const [renameNewName, setRenameNewName] = useState("");

  const [deleteModal, setDeleteModal] = useState<DeleteModalState>({
    isOpen: false,
    path: "",
    isDir: false,
  });

  const [actionError, setActionError] = useState<string | null>(null);

  const toggleFolder = (relPath: string) => {
    setExpandedFolders((prev) => ({
      ...prev,
      [relPath]: !prev[relPath],
    }));
  };

  const handleFileClick = async (relPath: string) => {
    try {
      await openFile(relPath);
      onSelectView("writing");
    } catch {
      // Error handled in context
    }
  };

  const startInlineCreate = (isDir: boolean, parentPath: string = "") => {
    setInlineError(null);
    setInlineName("");
    setInlineCreate({ isDir, parentPath });
    if (parentPath) {
      setExpandedFolders((prev) => ({ ...prev, [parentPath]: true }));
    }
  };

  const handleInlineSubmit = async () => {
    if (!inlineCreate) return;
    const name = inlineName.trim();
    if (!name) {
      setInlineCreate(null);
      setInlineError(null);
      return;
    }

    const fullPath = inlineCreate.parentPath
      ? `${inlineCreate.parentPath}/${name}`
      : name;

    try {
      await createWorkspaceFileOrFolder(fullPath, inlineCreate.isDir);
      const wasDir = inlineCreate.isDir;
      const createdPath = fullPath;
      setInlineCreate(null);
      setInlineName("");
      setInlineError(null);

      if (wasDir) {
        setExpandedFolders((prev) => ({ ...prev, [createdPath]: true }));
      } else {
        await openFile(createdPath);
        onSelectView("writing");
      }
    } catch (err: unknown) {
      if (err instanceof Error) {
        setInlineError(err.message);
      } else {
        setInlineError("Failed to create entry");
      }
    }
  };

  const handleInlineKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter") {
      e.preventDefault();
      void handleInlineSubmit();
    } else if (e.key === "Escape") {
      e.preventDefault();
      setInlineCreate(null);
      setInlineName("");
      setInlineError(null);
    }
  };

  const openRenameDialog = (item: FileTreeItem) => {
    setActionError(null);
    setRenameModal({
      isOpen: true,
      oldPath: item.relative_path,
      currentName: item.name,
    });
    setRenameNewName(item.name);
  };

  const handleRenameSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const newName = renameNewName.trim();
    if (!newName || newName === renameModal.currentName) {
      setRenameModal({ isOpen: false, oldPath: "", currentName: "" });
      return;
    }

    const pathParts = renameModal.oldPath.split("/");
    pathParts[pathParts.length - 1] = newName;
    const newPath = pathParts.join("/");

    try {
      await renameWorkspaceFileOrFolder(renameModal.oldPath, newPath);
      setRenameModal({ isOpen: false, oldPath: "", currentName: "" });
    } catch (err: unknown) {
      if (err instanceof Error) setActionError(err.message);
    }
  };

  const openDeleteDialog = (item: FileTreeItem) => {
    setActionError(null);
    setDeleteModal({
      isOpen: true,
      path: item.relative_path,
      isDir: item.is_dir,
    });
  };

  const handleDeleteConfirm = async () => {
    try {
      await deleteWorkspaceFileOrFolder(deleteModal.path);
      setDeleteModal({ isOpen: false, path: "", isDir: false });
    } catch (err: unknown) {
      if (err instanceof Error) setActionError(err.message);
    }
  };

  // Helper for file type icons & colors
  const getFileIcon = (fileName: string) => {
    const ext = fileName.split(".").pop()?.toLowerCase();
    if (ext === "py") {
      return <IconFileText size={14} className="node-icon file-icon icon-python" />;
    }
    if (ext === "ts" || ext === "tsx" || ext === "js" || ext === "jsx") {
      return <IconFileText size={14} className="node-icon file-icon icon-code" />;
    }
    if (ext === "md" || ext === "txt" || ext === "tex") {
      return <IconFileText size={14} className="node-icon file-icon icon-doc" />;
    }
    if (ext === "json" || ext === "yaml" || ext === "yml") {
      return <IconFileText size={14} className="node-icon file-icon icon-json" />;
    }
    if (ext === "pdf") {
      return <IconFile size={14} className="node-icon file-icon icon-pdf" />;
    }
    return <IconFileText size={14} className="node-icon file-icon" />;
  };

  // Filter out system/dependency folders unless user toggles showHiddenItems
  const filterItems = (items: FileTreeItem[]): FileTreeItem[] => {
    if (showHiddenItems) return items;
    return items.filter((item) => !HIDDEN_PATTERNS.has(item.name));
  };

  // Inline input row for file/folder creation
  const renderInlineInputRow = (depth: number) => {
    if (!inlineCreate) return null;
    return (
      <div
        className="tree-row inline-create-row"
        style={{ paddingLeft: `${8 + depth * 12}px` }}
      >
        <span className="tree-spacer" />
        {inlineCreate.isDir ? (
          <IconFolder size={14} className="node-icon folder-icon" />
        ) : (
          <IconFile size={14} className="node-icon file-icon" />
        )}
        <div className="inline-input-wrapper">
          <input
            type="text"
            className="tree-inline-input"
            value={inlineName}
            onChange={(e) => {
              setInlineName(e.target.value);
              setInlineError(null);
            }}
            onKeyDown={handleInlineKeyDown}
            onBlur={() => {
              if (!inlineName.trim()) {
                setInlineCreate(null);
                setInlineError(null);
              }
            }}
            placeholder={
              inlineCreate.isDir
                ? "Folder name (Enter to confirm, Esc to cancel)"
                : "File name (Enter to confirm, Esc to cancel)"
            }
            autoFocus
          />
          {inlineError && (
            <div className="inline-create-error-tooltip" title={inlineError}>
              {inlineError}
            </div>
          )}
        </div>
      </div>
    );
  };

  // Recursive Tree Node Component
  const renderTreeNodes = (items: FileTreeItem[], depth: number = 0): React.ReactNode => {
    const visibleItems = filterItems(items);

    return visibleItems.map((item) => {
      const isDir = item.is_dir;
      const isExpanded = Boolean(expandedFolders[item.relative_path]);
      const isActive = activeFile?.relative_path === item.relative_path;

      if (isDir) {
        return (
          <div key={item.relative_path} className="tree-folder-block">
            <div
              className="tree-row folder-row"
              style={{ paddingLeft: `${8 + depth * 12}px` }}
            >
              <button
                className="tree-expand-toggle"
                onClick={() => toggleFolder(item.relative_path)}
                type="button"
                aria-label={isExpanded ? "Collapse Folder" : "Expand Folder"}
              >
                {isExpanded ? (
                  <IconChevronDown size={12} />
                ) : (
                  <IconChevronRight size={12} />
                )}
              </button>

              <button
                className="tree-item-label-btn"
                onClick={() => toggleFolder(item.relative_path)}
                type="button"
                title={item.relative_path}
              >
                {isExpanded ? (
                  <IconFolderOpen size={14} className="node-icon folder-icon" />
                ) : (
                  <IconFolder size={14} className="node-icon folder-icon" />
                )}
                <span className="node-name">{item.name}</span>
              </button>

              <div className="node-inline-actions">
                <button
                  className="mini-node-action"
                  onClick={(e) => {
                    e.stopPropagation();
                    startInlineCreate(false, item.relative_path);
                  }}
                  title="New File in Folder"
                  type="button"
                >
                  <IconPlus size={12} />
                </button>
                <button
                  className="mini-node-action"
                  onClick={(e) => {
                    e.stopPropagation();
                    openRenameDialog(item);
                  }}
                  title="Rename Folder"
                  type="button"
                >
                  <IconEdit size={12} />
                </button>
                <button
                  className="mini-node-action danger"
                  onClick={(e) => {
                    e.stopPropagation();
                    openDeleteDialog(item);
                  }}
                  title="Delete Folder"
                  type="button"
                >
                  <IconTrash size={12} />
                </button>
              </div>
            </div>

            {isExpanded && (
              <div className="tree-sub-list">
                {inlineCreate && inlineCreate.parentPath === item.relative_path && (
                  renderInlineInputRow(depth + 1)
                )}
                {item.children && item.children.length > 0
                  ? renderTreeNodes(item.children, depth + 1)
                  : !inlineCreate || inlineCreate.parentPath !== item.relative_path ? (
                      <div
                        className="tree-empty-folder-hint"
                        style={{ paddingLeft: `${22 + depth * 12}px` }}
                      >
                        <span>(empty folder)</span>
                      </div>
                    ) : null}
              </div>
            )}
          </div>
        );
      }

      // Regular File Node
      return (
        <div
          key={item.relative_path}
          className={`tree-row file-row ${isActive ? "active-file-node" : ""}`}
          style={{ paddingLeft: `${8 + depth * 12}px` }}
        >
          <span className="tree-spacer" />
          <button
            className="tree-item-label-btn"
            onClick={() => void handleFileClick(item.relative_path)}
            title={`${item.relative_path} (${item.size || 0} bytes)`}
            type="button"
          >
            {getFileIcon(item.name)}
            <span className="node-name">{item.name}</span>
          </button>

          <div className="node-inline-actions">
            <button
              className="mini-node-action"
              onClick={(e) => {
                e.stopPropagation();
                openRenameDialog(item);
              }}
              title="Rename File"
              type="button"
            >
              <IconEdit size={12} />
            </button>
            <button
              className="mini-node-action danger"
              onClick={(e) => {
                e.stopPropagation();
                openDeleteDialog(item);
              }}
              title="Delete File"
              type="button"
            >
              <IconTrash size={12} />
            </button>
          </div>
        </div>
      );
    });
  };

  if (!isOpen) {
    return (
      <div className="workbench-explorer-collapsed">
        <button
          className="explorer-expand-btn"
          onClick={onToggle}
          title="Expand Explorer (Ctrl+B)"
          type="button"
          aria-label="Expand Explorer"
        >
          <IconFolder size={18} className="expand-icon" />
          <span className="vertical-label">EXPLORER</span>
        </button>
      </div>
    );
  }

  return (
    <aside className="workbench-explorer-panel" aria-label="Workspace Explorer">
      {/* Explorer Header & Action Toolbar */}
      <div className="explorer-header">
        <div className="header-title-row">
          <span className="explorer-title">EXPLORER</span>
          <div className="explorer-header-actions">
            {selectedWorkspace && (
              <>
                <button
                  className="action-icon-btn"
                  onClick={() => startInlineCreate(false, "")}
                  title="New File"
                  type="button"
                  aria-label="New File"
                >
                  <IconFile size={14} />
                </button>
                <button
                  className="action-icon-btn"
                  onClick={() => startInlineCreate(true, "")}
                  title="New Folder"
                  type="button"
                  aria-label="New Folder"
                >
                  <IconFolder size={14} />
                </button>
                <button
                  className={`action-icon-btn ${showHiddenItems ? "active-filter-btn" : ""}`}
                  onClick={() => setShowHiddenItems(!showHiddenItems)}
                  title={showHiddenItems ? "Hide Excluded Items" : "Show Excluded Items (.venv, .pytest_cache, etc.)"}
                  type="button"
                  aria-label="Toggle Excluded Files"
                >
                  {showHiddenItems ? <IconEyeOff size={14} /> : <IconEye size={14} />}
                </button>
              </>
            )}
            <button
              className="action-icon-btn"
              onClick={() => {
                void fetchWorkspaces();
                void fetchFileTree();
              }}
              title="Refresh Workspace"
              type="button"
              aria-label="Refresh Files"
            >
              <IconRefresh size={14} />
            </button>
            <button
              className="action-icon-btn collapse-btn"
              onClick={onToggle}
              title="Collapse Explorer (Ctrl+B)"
              type="button"
              aria-label="Collapse Explorer"
            >
              <IconChevronLeft size={14} />
            </button>
          </div>
        </div>
      </div>

      {/* Clean Filesystem Tree Body */}
      <div className="explorer-body-scrollable">
        {selectedWorkspace ? (
          <div className="project-tree-container">
            {/* Root Workspace Folder */}
            <div className="tree-root-header">
              <button
                className="tree-root-node"
                onClick={() => setIsRootExpanded(!isRootExpanded)}
                type="button"
              >
                <span className="tree-arrow">
                  {isRootExpanded ? (
                    <IconChevronDown size={14} />
                  ) : (
                    <IconChevronRight size={14} />
                  )}
                </span>
                <IconFolderOpen size={16} className="node-icon folder-icon" />
                <span className="root-workspace-name">{selectedWorkspace.name}</span>
              </button>
            </div>

            {/* Tree Children */}
            {isRootExpanded && (
              <div className="tree-children-list">
                {isFileTreeLoading && fileTree.length === 0 ? (
                  <div className="explorer-loading">
                    <LoadingSpinner size="small" label="Scanning files..." />
                  </div>
                ) : (
                  <>
                    {inlineCreate && inlineCreate.parentPath === "" && renderInlineInputRow(0)}
                    {fileTree.length === 0 && !inlineCreate ? (
                      <div className="tree-empty-notice">
                        <p>Workspace is empty.</p>
                        <button
                          className="button-primary-compact"
                          onClick={() => startInlineCreate(false, "")}
                          type="button"
                        >
                          <IconPlus size={12} /> Create First File
                        </button>
                      </div>
                    ) : (
                      renderTreeNodes(fileTree)
                    )}
                  </>
                )}
              </div>
            )}
          </div>
        ) : (
          <div className="no-active-workspace-box">
            <IconFolder size={24} className="empty-hint-icon" />
            <p>No workspace selected.</p>
            <button
              className="button-primary-compact"
              onClick={openCreateModal}
              type="button"
            >
              <IconPlus size={14} /> Create Workspace
            </button>
          </div>
        )}
      </div>

      {/* RENAME MODAL */}
      {renameModal.isOpen && (
        <div className="modal-backdrop" onClick={() => setRenameModal((prev) => ({ ...prev, isOpen: false }))}>
          <div className="modal-card dialog-card" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <span className="modal-title">
                <IconEdit size={16} /> Rename
              </span>
              <button
                className="modal-close-btn"
                onClick={() => setRenameModal((prev) => ({ ...prev, isOpen: false }))}
                type="button"
              >
                <IconClose size={14} />
              </button>
            </div>
            <form onSubmit={handleRenameSubmit}>
              <div className="modal-body-content">
                <div className="input-group">
                  <label htmlFor="rename-input">New Name:</label>
                  <input
                    id="rename-input"
                    type="text"
                    className="modal-text-input"
                    value={renameNewName}
                    onChange={(e) => setRenameNewName(e.target.value)}
                    autoFocus
                    required
                  />
                </div>
                {actionError && <p className="modal-error-text">{actionError}</p>}
              </div>
              <div className="modal-actions">
                <button
                  className="button-secondary"
                  onClick={() => setRenameModal((prev) => ({ ...prev, isOpen: false }))}
                  type="button"
                >
                  Cancel
                </button>
                <button
                  className="button-primary"
                  type="submit"
                  disabled={!renameNewName.trim() || renameNewName === renameModal.currentName}
                >
                  Rename
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* DELETE MODAL */}
      {deleteModal.isOpen && (
        <div className="modal-backdrop" onClick={() => setDeleteModal((prev) => ({ ...prev, isOpen: false }))}>
          <div className="modal-card dialog-card danger-card" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <span className="modal-title">
                <IconTrash size={16} /> Confirm Deletion
              </span>
              <button
                className="modal-close-btn"
                onClick={() => setDeleteModal((prev) => ({ ...prev, isOpen: false }))}
                type="button"
              >
                <IconClose size={14} />
              </button>
            </div>
            <div className="modal-body-content">
              <p>
                Are you sure you want to delete <strong>{deleteModal.path}</strong>?
              </p>
              <p className="danger-warning">This action cannot be undone.</p>
              {actionError && <p className="modal-error-text">{actionError}</p>}
            </div>
            <div className="modal-actions">
              <button
                className="button-secondary"
                onClick={() => setDeleteModal((prev) => ({ ...prev, isOpen: false }))}
                type="button"
              >
                Cancel
              </button>
              <button
                className="button-danger"
                onClick={handleDeleteConfirm}
                type="button"
              >
                Delete Permanently
              </button>
            </div>
          </div>
        </div>
      )}
    </aside>
  );
};
