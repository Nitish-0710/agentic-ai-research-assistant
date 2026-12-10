import React from "react";
import { useWorkspace } from "../../context/useWorkspace";
import { WorkbenchViewType } from "../workbench/TopMenuBar";
import { ResearchEditorPanel } from "./ResearchEditorPanel";
import { WorkspaceDetailView } from "../workspaces/WorkspaceDetailView";
import { WorkspaceList } from "../workspaces/WorkspaceList";
import { IconFileText } from "../icons/SvgIcons";

interface ResearchWorkspaceViewProps {
  activeView: WorkbenchViewType;
  onSelectView: (view: WorkbenchViewType) => void;
}

export const ResearchWorkspaceView: React.FC<ResearchWorkspaceViewProps> = ({
  activeView,
  onSelectView,
}) => {
  const { openFiles, activeFile, selectedWorkspace } = useWorkspace();
  const hasOpenFiles = openFiles.length > 0 || Boolean(activeFile);

  if (activeView === "workspace-config") {
    return (
      <div className="workbench-main-viewport">
        <WorkspaceDetailView
          onShowAllWorkspaces={() => onSelectView("workspaces-list")}
        />
      </div>
    );
  }

  if (activeView === "workspaces-list") {
    return (
      <div className="workbench-main-viewport">
        <WorkspaceList />
      </div>
    );
  }

  return (
    <div className="workbench-main-viewport">
      {hasOpenFiles ? (
        <ResearchEditorPanel />
      ) : (
        <div className="center-empty-viewport">
          <div className="empty-state-card">
            <IconFileText size={48} className="empty-state-icon" />
            <h2 className="empty-state-title">Open a file to begin</h2>
            <p className="empty-state-subtitle">
              Select a file from the Workspace Explorer on the left, or create a new file to begin editing.
            </p>
            {selectedWorkspace && (
              <div className="empty-state-workspace-hint">
                Workspace: <strong>{selectedWorkspace.name}</strong>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
