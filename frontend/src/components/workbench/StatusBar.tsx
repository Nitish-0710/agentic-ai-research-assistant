import React from "react";
import { useWorkflow } from "../../context/useWorkflow";
import { LoadingSpinner } from "../LoadingSpinner";
import { IconFolder, IconSparkles } from "../icons/SvgIcons";

interface StatusBarProps {
  isExplorerOpen: boolean;
  onToggleExplorer: () => void;
  isAgentPanelOpen: boolean;
  onToggleAgentPanel: () => void;
}

export const StatusBar: React.FC<StatusBarProps> = ({
  isExplorerOpen,
  onToggleExplorer,
  isAgentPanelOpen,
  onToggleAgentPanel,
}) => {
  const { activeWorkflow, isExecuting } = useWorkflow();

  const completedCount = activeWorkflow?.completed_tasks?.length || 0;
  const pendingCount = activeWorkflow?.pending_tasks?.length || 0;
  const totalTasks = completedCount + pendingCount;

  return (
    <footer className="workbench-status-bar" aria-label="Status Bar">
      {/* Left items: Panel toggles & Active Workspace */}
      <div className="status-bar-left">
        <button
          className={`status-toggle-btn ${isExplorerOpen ? "active" : ""}`}
          onClick={onToggleExplorer}
          title={`${isExplorerOpen ? "Collapse" : "Expand"} Left Workspace Explorer (Ctrl+B)`}
          type="button"
        >
          <IconFolder size={14} className="status-icon" />
          <span>Explorer</span>
        </button>

        <button
          className={`status-toggle-btn ${isAgentPanelOpen ? "active" : ""}`}
          onClick={onToggleAgentPanel}
          title={`${isAgentPanelOpen ? "Collapse" : "Expand"} Right Agent Chat Pane (Ctrl+J)`}
          type="button"
        >
          <IconSparkles size={14} className="status-icon" />
          <span>Agent</span>
        </button>

      </div>

      {/* Center items: Workflow & Task progress */}
      <div className="status-bar-center">
        {isExecuting ? (
          <div className="status-item running-item">
            <LoadingSpinner size="small" label="" />
            <span className="status-pulse-text">Research Assistant Active...</span>
          </div>
        ) : activeWorkflow ? (
          <div className="status-item">
            <span className="status-label">Status:</span>
            <span className={`status-pill-mini status-${activeWorkflow.status.toLowerCase()}`}>
              {activeWorkflow.status.charAt(0) +
                activeWorkflow.status.slice(1).toLowerCase().replace(/_/g, " ")}
            </span>
            {totalTasks > 0 && (
              <span className="status-sub-metric">
                Steps: {completedCount}/{totalTasks}
              </span>
            )}
          </div>
        ) : (
          <div className="status-item idle-item">
            <span>Ready</span>
          </div>
        )}
      </div>

    </footer>
  );
};

