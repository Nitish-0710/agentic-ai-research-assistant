import React, { useState } from "react";
import { useAuth } from "../auth/useAuth";
import { WorkspaceProvider } from "../context/WorkspaceProvider";
import { WorkflowProvider } from "../context/WorkflowProvider";
import { useWorkspace } from "../context/useWorkspace";
import { WorkspaceSelector } from "./workspaces/WorkspaceSelector";
import { WorkspaceList } from "./workspaces/WorkspaceList";
import { WorkspaceDetailView } from "./workspaces/WorkspaceDetailView";
import { WorkspaceCreateModal } from "./workspaces/WorkspaceCreateModal";
import { WorkspaceDeleteModal } from "./workspaces/WorkspaceDeleteModal";
import { ResearchWorkspaceView } from "./research/ResearchWorkspaceView";

const AppShellMainContent: React.FC = () => {
  const { userEmail, logout } = useAuth();
  const { selectedWorkspace } = useWorkspace();
  const [activeTab, setActiveTab] = useState<"research" | "config" | "list">("research");

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="header-left-group">
          <div className="header-brand">
            <span className="brand-icon">🔬</span>
            <h1 className="header-title">Agentic AI Research Assistant</h1>
            <span className="version-badge">Phase 11.4</span>
          </div>

          <WorkspaceSelector />
        </div>

        <div className="header-user-actions">
          <div className="user-info">
            <span className="user-status-dot" title="Authenticated" />
            <span className="user-email">{userEmail || "Authenticated User"}</span>
          </div>

          <button onClick={logout} className="logout-button" type="button">
            Sign Out
          </button>
        </div>
      </header>

      <div className="app-subnav">
        <div className="subnav-tabs">
          <button
            className={`subnav-tab ${activeTab === "research" ? "active" : ""}`}
            onClick={() => setActiveTab("research")}
            type="button"
          >
            🧠 Research Suite
            {selectedWorkspace ? ` (${selectedWorkspace.name})` : ""}
          </button>
          <button
            className={`subnav-tab ${activeTab === "config" ? "active" : ""}`}
            onClick={() => setActiveTab("config")}
            type="button"
          >
            📂 Workspace Config
          </button>
          <button
            className={`subnav-tab ${activeTab === "list" ? "active" : ""}`}
            onClick={() => setActiveTab("list")}
            type="button"
          >
            📋 All Workspaces
          </button>
        </div>
      </div>

      <main className="app-main">
        {activeTab === "research" ? (
          <ResearchWorkspaceView />
        ) : activeTab === "config" && selectedWorkspace ? (
          <WorkspaceDetailView onShowAllWorkspaces={() => setActiveTab("list")} />
        ) : (
          <WorkspaceList />
        )}
      </main>

      <WorkspaceCreateModal />
      <WorkspaceDeleteModal />
    </div>
  );
};

export const AppShell: React.FC = () => {
  return (
    <WorkspaceProvider>
      <WorkflowProvider>
        <AppShellMainContent />
      </WorkflowProvider>
    </WorkspaceProvider>
  );
};
