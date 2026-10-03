import React, { useState } from "react";
import { useWorkspace } from "../../context/useWorkspace";
import { LoadingSpinner } from "../LoadingSpinner";

export const WorkspaceCreateModal: React.FC = () => {
  const {
    isCreateModalOpen,
    closeCreateModal,
    createWorkspace,
    isSubmitting,
    error,
    clearWorkspaceError,
  } = useWorkspace();

  const [name, setName] = useState("");
  const [rootPath, setRootPath] = useState("");
  const [formError, setFormError] = useState<string | null>(null);

  if (!isCreateModalOpen) return null;

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setFormError(null);
    clearWorkspaceError();

    const trimmedName = name.trim();
    const trimmedPath = rootPath.trim();

    if (!trimmedName) {
      setFormError("Workspace name is required.");
      return;
    }
    if (!trimmedPath) {
      setFormError("Root directory path is required.");
      return;
    }

    try {
      await createWorkspace({
        name: trimmedName,
        root_path: trimmedPath,
      });
      setName("");
      setRootPath("");
    } catch {
      // Error handled in WorkspaceProvider and displayed below
    }
  };

  const displayedError = formError || error;

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true">
      <div className="modal-card">
        <div className="modal-header">
          <h2 className="modal-title">Create Research Workspace</h2>
          <button
            className="modal-close-btn"
            onClick={closeCreateModal}
            disabled={isSubmitting}
            type="button"
            aria-label="Close"
          >
            ✕
          </button>
        </div>

        {displayedError && (
          <div className="error-banner" role="alert">
            <span className="error-icon">⚠️</span>
            <span className="error-message">{displayedError}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="modal-form">
          <div className="form-group">
            <label htmlFor="ws-name-input" className="form-label">
              Workspace Name
            </label>
            <input
              id="ws-name-input"
              type="text"
              className="form-input"
              placeholder="e.g. Quantum AI Research Project"
              value={name}
              onChange={(e) => {
                setName(e.target.value);
                if (formError) setFormError(null);
              }}
              disabled={isSubmitting}
              required
            />
            <span className="field-help">
              A descriptive name for your research collection or publication workspace.
            </span>
          </div>

          <div className="form-group">
            <label htmlFor="ws-path-input" className="form-label">
              Root Directory Path
            </label>
            <input
              id="ws-path-input"
              type="text"
              className="form-input"
              placeholder="e.g. ./research-workspace or /path/to/papers"
              value={rootPath}
              onChange={(e) => {
                setRootPath(e.target.value);
                if (formError) setFormError(null);
              }}
              disabled={isSubmitting}
              required
            />
            <span className="field-help">
              Path to the local directory containing research papers, PDFs, notes, or manuscript drafts.
            </span>
          </div>

          <div className="modal-actions">
            <button
              type="button"
              className="button-secondary"
              onClick={closeCreateModal}
              disabled={isSubmitting}
            >
              Cancel
            </button>
            <button
              type="submit"
              className="button-primary"
              disabled={isSubmitting || !name.trim() || !rootPath.trim()}
            >
              {isSubmitting ? (
                <LoadingSpinner size="small" label="Registering..." />
              ) : (
                "Create Workspace"
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
