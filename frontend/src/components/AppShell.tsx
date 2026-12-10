import React, { useState, useEffect, useCallback } from "react";
import { WorkspaceProvider } from "../context/WorkspaceProvider";
import { WorkflowProvider } from "../context/WorkflowProvider";
import { useWorkspace } from "../context/useWorkspace";
import { TopMenuBar, WorkbenchViewType } from "./workbench/TopMenuBar";
import { WorkspaceExplorer } from "./workbench/WorkspaceExplorer";
import { AgentPanel } from "./workbench/AgentPanel";
import { StatusBar } from "./workbench/StatusBar";
import { ResearchWorkspaceView } from "./research/ResearchWorkspaceView";
import { WorkspaceCreateModal } from "./workspaces/WorkspaceCreateModal";
import { WorkspaceDeleteModal } from "./workspaces/WorkspaceDeleteModal";
import { ToastContainer } from "./notifications/ToastContainer";

import { WorkspaceSearchPane } from "./workbench/WorkspaceSearchPane";
import { IconFiles, IconSearch } from "./icons/SvgIcons";

const AppShellMainContent: React.FC = () => {
  const [activeView, setActiveView] = useState<WorkbenchViewType>("writing");
  const [activeSidebarTab, setActiveSidebarTab] = useState<"explorer" | "search">("explorer");
  const [focusReplaceTrigger, setFocusReplaceTrigger] = useState(false);
  const [isExplorerOpen, setIsExplorerOpen] = useState(true);
  const [isAgentPanelOpen, setIsAgentPanelOpen] = useState(true);
  const [isStatusBarOpen, setIsStatusBarOpen] = useState(true);

  const { openCreateModal, activeFile, draftContents, saveActiveFile } = useWorkspace();

  const handleOpenSearch = useCallback((focusReplace: boolean = false) => {
    setIsExplorerOpen(true);
    setActiveSidebarTab("search");
    setFocusReplaceTrigger(focusReplace);
  }, []);

  const handleActivityBarClick = (tab: "explorer" | "search") => {
    if (!isExplorerOpen) {
      setIsExplorerOpen(true);
      setActiveSidebarTab(tab);
    } else if (activeSidebarTab === tab) {
      setIsExplorerOpen(false);
    } else {
      setActiveSidebarTab(tab);
    }
  };

  useEffect(() => {
    const handleGlobalKeyDown = (e: KeyboardEvent) => {
      // Must have Ctrl or Cmd key without Alt key
      if (!(e.ctrlKey || e.metaKey) || e.altKey) {
        return;
      }

      const key = e.key.toLowerCase();

      if (e.shiftKey) {
        if (key === "f") {
          e.preventDefault();
          handleOpenSearch(false);
        } else if (key === "h") {
          e.preventDefault();
          handleOpenSearch(true);
        } else if (key === "e") {
          e.preventDefault();
          setIsExplorerOpen(true);
          setActiveSidebarTab("explorer");
        }
        return;
      }

      if (key === "b") {
        e.preventDefault();
        setIsExplorerOpen((prev) => !prev);
      } else if (key === "j") {
        e.preventDefault();
        setIsAgentPanelOpen((prev) => !prev);
      } else if (key === "n") {
        e.preventDefault();
        void openCreateModal();
      } else if (key === "s") {
        e.preventDefault();
        if (activeFile) {
          const content = draftContents[activeFile.relative_path] ?? activeFile.content;
          void saveActiveFile(content, activeFile.relative_path);
        }
      }
    };

    window.addEventListener("keydown", handleGlobalKeyDown);
    return () => {
      window.removeEventListener("keydown", handleGlobalKeyDown);
    };
  }, [openCreateModal, activeFile, draftContents, saveActiveFile, handleOpenSearch]);

  return (
    <div className="workbench-app">
      {/* Top Application Menu */}
      <TopMenuBar
        activeView={activeView}
        onSelectView={setActiveView}
        isExplorerOpen={isExplorerOpen}
        onToggleExplorer={() => setIsExplorerOpen(!isExplorerOpen)}
        isAgentPanelOpen={isAgentPanelOpen}
        onToggleAgentPanel={() => setIsAgentPanelOpen(!isAgentPanelOpen)}
        isStatusBarOpen={isStatusBarOpen}
        onToggleStatusBar={() => setIsStatusBarOpen(!isStatusBarOpen)}
        onOpenSearch={handleOpenSearch}
      />

      {/* Main Workbench Body: Activity Bar | Left Pane (Explorer/Search) | Center Main Workspace | Right Agent Panel */}
      <div className="workbench-body">
        {/* Left Activity Bar */}
        <aside className="workbench-activity-bar" aria-label="Activity Bar">
          <button
            className={`activity-bar-btn ${activeSidebarTab === "explorer" && isExplorerOpen ? "active" : ""}`}
            onClick={() => handleActivityBarClick("explorer")}
            title="Explorer (Ctrl+Shift+E)"
            type="button"
            aria-label="Explorer"
          >
            <IconFiles size={20} />
          </button>
          <button
            className={`activity-bar-btn ${activeSidebarTab === "search" && isExplorerOpen ? "active" : ""}`}
            onClick={() => handleActivityBarClick("search")}
            title="Search in Files (Ctrl+Shift+F)"
            type="button"
            aria-label="Search in Files"
          >
            <IconSearch size={20} />
          </button>
        </aside>

        {/* Left Content Sidebar */}
        {isExplorerOpen && (
          <div className="workbench-left-pane">
            {activeSidebarTab === "explorer" ? (
              <WorkspaceExplorer
                isOpen={isExplorerOpen}
                onToggle={() => setIsExplorerOpen(!isExplorerOpen)}
                activeView={activeView}
                onSelectView={setActiveView}
              />
            ) : (
              <WorkspaceSearchPane
                isOpen={isExplorerOpen}
                onToggle={() => setIsExplorerOpen(!isExplorerOpen)}
                onSelectView={setActiveView}
                initialFocusReplace={focusReplaceTrigger}
              />
            )}
          </div>
        )}

        <main className="workbench-center-area">
          <ResearchWorkspaceView
            activeView={activeView}
            onSelectView={setActiveView}
          />
        </main>

        <AgentPanel
          isOpen={isAgentPanelOpen}
          onToggle={() => setIsAgentPanelOpen(!isAgentPanelOpen)}
        />
      </div>

      {/* Bottom Status Area */}
      {isStatusBarOpen && (
        <StatusBar
          isExplorerOpen={isExplorerOpen}
          onToggleExplorer={() => setIsExplorerOpen(!isExplorerOpen)}
          isAgentPanelOpen={isAgentPanelOpen}
          onToggleAgentPanel={() => setIsAgentPanelOpen(!isAgentPanelOpen)}
        />
      )}

      {/* Modals & Notifications */}
      <ToastContainer />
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
