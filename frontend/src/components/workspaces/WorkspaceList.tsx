import React, { useState } from "react";
import { useWorkspace } from "../../context/useWorkspace";
import { LoadingSpinner } from "../LoadingSpinner";

export const WorkspaceList: React.FC = () => {
  const {
    workspaces,
    selectedWorkspace,
    selectWorkspace,
    openCreateModal,
    promptDeleteWorkspace,
    isLoading,
    error,
    fetchWorkspaces,
  } = useWorkspace();

  const [searchTerm, setSearchTerm] = useState("");

  const filteredWorkspaces = workspaces.filter(
    (ws) =>
      ws.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      ws.root_path.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const formatDate = (dateString: string) => {
    try {
      return new Date(dateString).toLocaleDateString(undefined, {
        year: "numeric",
        month: "short",
        day: "numeric",
      });
    } catch {
      return dateString;
    }
  };

  if (isLoading && workspaces.length === 0) {
    return (
      <div className="workspace-loading-state">
        <LoadingSpinner size="large" label="Loading research workspaces..." />
      </div>
    );
  }

  return (
    <div className="workspace-list-container">
      <div className="list-toolbar">
        <div className="search-box">
          <span className="search-icon">🔍</span>
          <input
            type="text"
            className="search-input"
            placeholder="Search workspaces by name or path..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />
        </div>

        <button
          className="button-primary"
          onClick={openCreateModal}
          type="button"
        >
          <span>+</span> Create Workspace
        </button>
      </div>

      {error && (
        <div className="error-banner" role="alert">
          <span className="error-icon">⚠️</span>
          <span className="error-message">{error}</span>
          <button
            className="retry-btn"
            onClick={fetchWorkspaces}
            type="button"
          >
            Retry
          </button>
        </div>
      )}

      {workspaces.length === 0 ? (
        <div className="empty-workspace-state">
          <div className="empty-icon">📂</div>
          <h3>No Research Workspaces Found</h3>
          <p>
            Create your first workspace to organize research papers, manuscript drafts, and contextual AI analysis.
          </p>
          <button
            className="button-primary"
            onClick={openCreateModal}
            type="button"
          >
            Create Workspace Now
          </button>
        </div>
      ) : filteredWorkspaces.length === 0 ? (
        <div className="empty-search-state">
          <p>No workspaces match your search query "{searchTerm}".</p>
          <button
            className="button-secondary"
            onClick={() => setSearchTerm("")}
            type="button"
          >
            Clear Search
          </button>
        </div>
      ) : (
        <div className="workspace-grid">
          {filteredWorkspaces.map((ws) => {
            const isSelected = selectedWorkspace?.id === ws.id;

            return (
              <div
                key={ws.id}
                className={`workspace-card ${isSelected ? "selected" : ""}`}
              >
                <div className="card-top">
                  <div className="card-header-left">
                    <span className="folder-badge">📂</span>
                    <h3 className="workspace-card-title">{ws.name}</h3>
                  </div>

                  <span
                    className={`ws-status-badge status-${ws.status.toLowerCase()}`}
                  >
                    {ws.status}
                  </span>
                </div>

                <div className="card-details">
                  <div className="detail-item">
                    <span className="detail-label">Root Path:</span>
                    <code className="detail-value">{ws.root_path}</code>
                  </div>
                  <div className="detail-item">
                    <span className="detail-label">Created:</span>
                    <span className="detail-value">
                      {formatDate(ws.created_at)}
                    </span>
                  </div>
                </div>

                <div className="card-actions">
                  <button
                    className={`select-btn ${isSelected ? "btn-active" : ""}`}
                    onClick={() => selectWorkspace(ws)}
                    type="button"
                  >
                    {isSelected ? "Active Workspace" : "Open Workspace"}
                  </button>

                  <button
                    className="delete-icon-btn"
                    onClick={() => promptDeleteWorkspace(ws)}
                    type="button"
                    title="Delete workspace registration"
                    aria-label={`Delete workspace ${ws.name}`}
                  >
                    🗑️
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
