import React from "react";
import { useAuth } from "../auth/useAuth";

export const AppShell: React.FC = () => {
  const { userEmail, logout } = useAuth();

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="header-brand">
          <span className="brand-icon">🔬</span>
          <h1 className="header-title">Agentic AI Research Assistant</h1>
          <span className="version-badge">v11.1 Shell</span>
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

      <main className="app-main">
        <div className="workspace-placeholder-card">
          <div className="placeholder-icon">📂</div>
          <h2 className="placeholder-title">Research Workspace</h2>
          <p className="placeholder-description">
            Welcome to the Agentic AI Research Assistant application shell.
            Workspace management, project context configuration, and multi-agent AI research tools will be mounted here in Phase 11.2.
          </p>
          <div className="placeholder-status-list">
            <div className="status-item status-active">
              <span className="status-indicator">✓</span>
              <span>Authentication Service Connected (Phase 11.1)</span>
            </div>
            <div className="status-item status-pending">
              <span className="status-indicator">○</span>
              <span>Workspace Management Integration (Phase 11.2)</span>
            </div>
            <div className="status-item status-pending">
              <span className="status-indicator">○</span>
              <span>Goal-Driven Adaptive Agent Runtime UI (Phase 11.3)</span>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
};
