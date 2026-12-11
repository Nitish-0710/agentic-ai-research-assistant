import React, { useState } from "react";
import { useWorkflow } from "../../context/useWorkflow";
import { suggestPrompt } from "../../utils/promptBus";
import { RunView } from "./RunView";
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

const STARTS = [
  {
    title: "Write a paper about this project",
    hint: "Reads your code, then ten agents write it",
    text: "Write a research paper about this project.",
    quick: false,
  },
  {
    title: "Write a literature survey",
    hint: "Finds and compares published work",
    text: "Write a literature survey on ",
    quick: false,
  },
  {
    title: "Ask about the files",
    hint: "A short answer, without a research run",
    text: "What does this project do?",
    quick: true,
  },
];

export const ResearchWorkspaceView: React.FC<ResearchWorkspaceViewProps> = ({
  activeView,
  onSelectView,
}) => {
  const { openFiles, activeFile, selectedWorkspace } = useWorkspace();
  const hasOpenFiles = openFiles.length > 0 || Boolean(activeFile);
  const { activeWorkflow } = useWorkflow();

  // opening a file shows the files; choosing a chat shows its run
  const runId = activeWorkflow?.workflow_id ?? null;
  const [center, setCenter] = useState<"run" | "files">("run");
  const [seen, setSeen] = useState({ file: activeFile, runId });
  if (seen.file !== activeFile || seen.runId !== runId) {
    setSeen({ file: activeFile, runId });
    if (seen.runId !== runId && runId) setCenter("run");
    else if (seen.file !== activeFile && activeFile) setCenter("files");
  }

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

  const showRun = Boolean(activeWorkflow) && (center === "run" || !hasOpenFiles);

  return (
    <div className="workbench-main-viewport">
      {activeWorkflow && hasOpenFiles && (
        <div className="center-switch">
          <button
            type="button"
            className={`run-tab ${showRun ? "active" : ""}`}
            onClick={() => setCenter("run")}
          >
            Research run
          </button>
          <button
            type="button"
            className={`run-tab ${showRun ? "" : "active"}`}
            onClick={() => setCenter("files")}
          >
            Files
          </button>
        </div>
      )}
      {showRun ? (
        <RunView key={runId} onShowFiles={() => setCenter("files")} />
      ) : hasOpenFiles ? (
        <ResearchEditorPanel />
      ) : (
        <div className="center-empty-viewport">
          <div className="empty-state-card">
            <IconFileText size={40} className="empty-state-icon" />
            <h2 className="empty-state-title">What would you like to do?</h2>
            {selectedWorkspace ? (
              <>
                <div className="start-actions">
                  {STARTS.map((start) => (
                    <button
                      key={start.title}
                      type="button"
                      className="start-action"
                      onClick={() => suggestPrompt(start.text, start.quick)}
                    >
                      <strong>{start.title}</strong>
                      <span>{start.hint}</span>
                    </button>
                  ))}
                </div>
                <p className="empty-state-subtitle">
                  Each one fills the chat box so you can edit it. You can also open a file on the left.
                </p>
              </>
            ) : (
              <p className="empty-state-subtitle">Create or choose a workspace first.</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
