import React from "react";
import { useWorkspace } from "../../context/useWorkspace";

interface WorkspaceDetailViewProps {
  onShowAllWorkspaces: () => void;
}

export const WorkspaceDetailView: React.FC<WorkspaceDetailViewProps> = ({
  onShowAllWorkspaces,
}) => {
  const { selectedWorkspace, promptDeleteWorkspace, openCreateModal } =
    useWorkspace();

  if (!selectedWorkspace) {
    return (
      <div className="no-workspace-selected">
        <div className="placeholder-icon">📂</div>
        <h2>No Workspace Selected</h2>
        <p>
          Select an existing research workspace or create a new one to begin organizing your papers and manuscripts.
        </p>
        <button
          className="button-primary"
          onClick={onShowAllWorkspaces}
          type="button"
        >
          View All Workspaces
        </button>
      </div>
    );
  }

  const formatDate = (dateString: string) => {
    try {
      return new Date(dateString).toLocaleString(undefined, {
        dateStyle: "medium",
        timeStyle: "short",
      });
    } catch {
      return dateString;
    }
  };

  return (
    <div className="workspace-detail-container">
      <div className="detail-banner">
        <div className="banner-left">
          <button
            className="back-link"
            onClick={onShowAllWorkspaces}
            type="button"
          >
            ← Workspaces Overview
          </button>
          <div className="banner-title-group">
            <span className="banner-icon">📂</span>
            <h2 className="banner-title">{selectedWorkspace.name}</h2>
            <span
              className={`ws-status-badge status-${selectedWorkspace.status.toLowerCase()}`}
            >
              {selectedWorkspace.status}
            </span>
          </div>
        </div>

        <div className="banner-right-actions">
          <button
            className="button-secondary"
            onClick={openCreateModal}
            type="button"
          >
            + New Workspace
          </button>
          <button
            className="button-danger-outline"
            onClick={() => promptDeleteWorkspace(selectedWorkspace)}
            type="button"
          >
            Delete Workspace
          </button>
        </div>
      </div>

      <div className="detail-sections">
        {/* Workspace Metadata Summary Card */}
        <div className="info-card">
          <h3 className="card-section-title">Workspace Configuration</h3>
          <div className="info-grid">
            <div className="info-box">
              <span className="box-label">Workspace ID</span>
              <code className="box-code">{selectedWorkspace.id}</code>
            </div>
            <div className="info-box">
              <span className="box-label">Root Directory Path</span>
              <code className="box-code">{selectedWorkspace.root_path}</code>
            </div>
            <div className="info-box">
              <span className="box-label">Lifecycle Status</span>
              <span className="box-status">
                <span
                  className={`ws-status-badge status-${selectedWorkspace.status.toLowerCase()}`}
                >
                  {selectedWorkspace.status}
                </span>
              </span>
            </div>
            <div className="info-box">
              <span className="box-label">Created At</span>
              <span className="box-value">
                {formatDate(selectedWorkspace.created_at)}
              </span>
            </div>
          </div>
        </div>

        {/* Resources & Document Context Section */}
        <div className="info-card">
          <div className="section-header">
            <h3 className="card-section-title">
              Workspace Resources & Document Indexing
            </h3>
            <span className="phase-tag">Phase 11.2 Realized</span>
          </div>

          <p className="section-intro">
            This workspace establishes an isolated research boundary. Papers, PDFs, manuscript drafts, and literature notes located inside <code>{selectedWorkspace.root_path}</code> are ingested and indexed by the backend Context Manager and ChromaDB Vector Store.
          </p>

          <div className="resource-cards-grid">
            <div className="resource-feature-card">
              <div className="feat-icon">📁</div>
              <div className="feat-info">
                <h4>Local File System Storage</h4>
                <p>
                  Files placed inside <code>{selectedWorkspace.root_path}</code> remain securely on your local disk. Deleting workspace registration does not remove files on disk.
                </p>
              </div>
            </div>

            <div className="resource-feature-card">
              <div className="feat-icon">⚡</div>
              <div className="feat-info">
                <h4>Indexing & Document Parsing</h4>
                <p>
                  Backend document parsers chunk text, compute embeddings, and build vector indexes for fast academic retrieval during agent execution.
                </p>
              </div>
            </div>

            <div className="resource-feature-card">
              <div className="feat-icon">🧠</div>
              <div className="feat-info">
                <h4>Project Memory & Isolation</h4>
                <p>
                  Project findings, key paper summaries, and conversation memories are strictly scoped to workspace ID <code>{selectedWorkspace.id}</code>.
                </p>
              </div>
            </div>

            <div className="resource-feature-card">
              <div className="feat-icon">🤖</div>
              <div className="feat-info">
                <h4>Adaptive AI Runtime Ready</h4>
                <p>
                  Literature search, paper analysis, research gap analysis, writing, and citation agents will operate within this active workspace context in Phase 11.3.
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
