import React from "react";
import { useWorkspace } from "../../context/useWorkspace";
import { LoadingSpinner } from "../LoadingSpinner";

export const WorkspaceDeleteModal: React.FC = () => {
  const {
    isDeleteModalOpen,
    workspaceToDelete,
    cancelDeleteWorkspace,
    deleteWorkspace,
    isSubmitting,
    error,
  } = useWorkspace();

  if (!isDeleteModalOpen || !workspaceToDelete) return null;

  const handleConfirm = async () => {
    try {
      await deleteWorkspace(workspaceToDelete.id);
    } catch {
      // Error maintained in workspace context
    }
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true">
      <div className="modal-card modal-card-danger">
        <div className="modal-header">
          <h2 className="modal-title">Delete Workspace Registration</h2>
          <button
            className="modal-close-btn"
            onClick={cancelDeleteWorkspace}
            disabled={isSubmitting}
            type="button"
            aria-label="Close"
          >
            ✕
          </button>
        </div>

        {error && (
          <div className="error-banner" role="alert">
            <span className="error-icon">⚠️</span>
            <span className="error-message">{error}</span>
          </div>
        )}

        <div className="modal-body-content">
          <p className="danger-warning-text">
            Are you sure you want to delete workspace{" "}
            <strong>"{workspaceToDelete.name}"</strong>?
          </p>
          <div className="preservation-notice">
            <span className="notice-icon">ℹ️</span>
            <span>
              <strong>File Preservation:</strong> Deleting workspace registration will
              remove workspace state from your assistant, but files on disk in{" "}
              <code>{workspaceToDelete.root_path}</code> will NOT be deleted.
            </span>
          </div>
        </div>

        <div className="modal-actions">
          <button
            type="button"
            className="button-secondary"
            onClick={cancelDeleteWorkspace}
            disabled={isSubmitting}
          >
            Cancel
          </button>
          <button
            type="button"
            className="button-danger"
            onClick={handleConfirm}
            disabled={isSubmitting}
          >
            {isSubmitting ? (
              <LoadingSpinner size="small" label="Deleting..." />
            ) : (
              "Confirm Delete"
            )}
          </button>
        </div>
      </div>
    </div>
  );
};
