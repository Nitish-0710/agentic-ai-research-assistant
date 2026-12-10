import React, { useState, useRef, useEffect } from "react";
import { useAuth } from "../../auth/useAuth";
import { useWorkspace } from "../../context/useWorkspace";
import { useWorkflow } from "../../context/useWorkflow";
import {
  IconSparkles,
  IconPlus,
  IconFolder,
  IconSettings,
  IconLogOut,
  IconPen,
  IconFileText,
  IconRefresh,
  IconTrash,
  IconLayers,
  IconSearch,
  IconBook,
  IconLightbulb,
  IconInfo,
  IconWarning,
  IconCheck,
  IconTerminal,
  IconSave,
} from "../icons/SvgIcons";

export type WorkbenchViewType =
  | "progress"
  | "search"
  | "analysis"
  | "review"
  | "gaps"
  | "outline"
  | "writing"
  | "citations"
  | "recommendations"
  | "reviewer"
  | "evidence"
  | "workspace-config"
  | "workspaces-list";

interface TopMenuBarProps {
  activeView: WorkbenchViewType;
  onSelectView: (view: WorkbenchViewType) => void;
  isExplorerOpen: boolean;
  onToggleExplorer: () => void;
  isAgentPanelOpen: boolean;
  onToggleAgentPanel: () => void;
  isStatusBarOpen: boolean;
  onToggleStatusBar: () => void;
  onOpenSearch?: (focusReplace?: boolean) => void;
}

type MenuKey = "file" | "edit" | "view" | "terminal" | "help" | null;

export const TopMenuBar: React.FC<TopMenuBarProps> = ({
  activeView,
  onSelectView,
  isExplorerOpen,
  onToggleExplorer,
  isAgentPanelOpen,
  onToggleAgentPanel,
  isStatusBarOpen,
  onToggleStatusBar,
  onOpenSearch,
}) => {
  const { userEmail, logout } = useAuth();
  const {
    selectedWorkspace,
    openCreateModal,
    clearWorkspaceError,
    activeFile,
    draftContents,
    isSavingFile,
    saveActiveFile,
    closeActiveFile,
  } = useWorkspace();
  const {
    activeWorkflow,
    isExecuting,
    clearActiveWorkflow,
    clearWorkflowError,
  } = useWorkflow();

  const [openMenu, setOpenMenu] = useState<MenuKey>(null);
  const menuContainerRef = useRef<HTMLDivElement>(null);

  // Close menus on outside click
  useEffect(() => {
    const handleDocumentClick = (e: MouseEvent) => {
      if (
        menuContainerRef.current &&
        !menuContainerRef.current.contains(e.target as Node)
      ) {
        setOpenMenu(null);
      }
    };
    document.addEventListener("mousedown", handleDocumentClick);
    return () => {
      document.removeEventListener("mousedown", handleDocumentClick);
    };
  }, []);

  const handleMenuClick = (menu: MenuKey) => {
    setOpenMenu((prev) => (prev === menu ? null : menu));
  };

  const closeMenu = () => setOpenMenu(null);

  const dispatchEditorCommand = (command: string) => {
    closeMenu();
    window.dispatchEvent(
      new CustomEvent("workbench:editor-command", { detail: command })
    );
  };

  const handleSaveActiveFile = async () => {
    closeMenu();
    if (!activeFile || isSavingFile) return;
    const currentContent = draftContents[activeFile.relative_path] ?? activeFile.content;
    try {
      await saveActiveFile(currentContent, activeFile.relative_path);
    } catch {
      // Error surfaced in workspace notifications/error state
    }
  };

  const handleCloseActiveFile = () => {
    closeMenu();
    if (!activeFile) return;
    const draft = draftContents[activeFile.relative_path];
    const isDirty = draft !== undefined && draft !== activeFile.content;
    if (isDirty) {
      const filename = activeFile.relative_path.split("/").pop() || activeFile.relative_path;
      const confirmClose = window.confirm(
        `"${filename}" has unsaved changes.\nDo you want to close it and discard your changes?`
      );
      if (!confirmClose) return;
    }
    closeActiveFile();
  };

  return (
    <header className="workbench-top-bar" ref={menuContainerRef}>
      {/* Brand Identity & Desktop Menus */}
      <div className="top-bar-left">
        <div className="workbench-brand" title="Research Assistant">
          <IconSparkles size={18} className="brand-logo-icon" />
          <span className="brand-app-name">Research Workbench</span>
        </div>

        {/* Application Menu Dropdowns */}
        <nav className="desktop-menu-bar" aria-label="Application Menu">
          {/* FILE MENU */}
          <div className="menu-item-wrapper">
            <button
              className={`menu-trigger-btn ${openMenu === "file" ? "active" : ""}`}
              onClick={() => handleMenuClick("file")}
              type="button"
            >
              File
            </button>
            {openMenu === "file" && (
              <div className="menu-dropdown-panel" role="menu">
                <button
                  className="menu-action-item"
                  onClick={() => {
                    closeMenu();
                    void openCreateModal();
                  }}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-icon"><IconPlus size={14} /></span>
                  <span className="item-label">New Research Workspace...</span>
                  <span className="item-shortcut">Ctrl+N</span>
                </button>
                <button
                  className="menu-action-item"
                  onClick={handleSaveActiveFile}
                  disabled={!activeFile || isSavingFile}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-icon"><IconSave size={14} /></span>
                  <span className="item-label">Save File</span>
                  <span className="item-shortcut">Ctrl+S</span>
                </button>
                <button
                  className="menu-action-item"
                  onClick={handleCloseActiveFile}
                  disabled={!activeFile}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-icon"><IconFileText size={14} /></span>
                  <span className="item-label">Close Active File</span>
                </button>
                <div className="menu-divider" />
                <button
                  className={`menu-action-item ${activeView === "workspaces-list" ? "active" : ""}`}
                  onClick={() => {
                    closeMenu();
                    onSelectView("workspaces-list");
                  }}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-icon"><IconFolder size={14} /></span>
                  <span className="item-label">Switch / Manage Workspaces</span>
                  {activeView === "workspaces-list" && <span className="item-shortcut"><IconCheck size={12} /></span>}
                </button>
                <button
                  className={`menu-action-item ${activeView === "workspace-config" ? "active" : ""}`}
                  onClick={() => {
                    closeMenu();
                    if (selectedWorkspace) onSelectView("workspace-config");
                  }}
                  disabled={!selectedWorkspace}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-icon"><IconSettings size={14} /></span>
                  <span className="item-label">Workspace Settings & Indexing</span>
                  {activeView === "workspace-config" && <span className="item-shortcut"><IconCheck size={12} /></span>}
                </button>
                <div className="menu-divider" />
                <button
                  className="menu-action-item"
                  onClick={() => {
                    closeMenu();
                    logout();
                  }}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-icon"><IconLogOut size={14} /></span>
                  <span className="item-label">Sign Out</span>
                </button>
              </div>
            )}
          </div>

          {/* EDIT MENU */}
          <div className="menu-item-wrapper">
            <button
              className={`menu-trigger-btn ${openMenu === "edit" ? "active" : ""}`}
              onClick={() => handleMenuClick("edit")}
              type="button"
            >
              Edit
            </button>
            {openMenu === "edit" && (
              <div className="menu-dropdown-panel" role="menu">
                <button
                  className="menu-action-item"
                  onClick={() => dispatchEditorCommand("undo")}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-label">Undo</span>
                  <span className="item-shortcut">Ctrl+Z</span>
                </button>
                <button
                  className="menu-action-item"
                  onClick={() => dispatchEditorCommand("redo")}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-label">Redo</span>
                  <span className="item-shortcut">Ctrl+Y</span>
                </button>

                <div className="menu-divider" />

                <button
                  className="menu-action-item"
                  onClick={() => dispatchEditorCommand("cut")}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-label">Cut</span>
                  <span className="item-shortcut">Ctrl+X</span>
                </button>
                <button
                  className="menu-action-item"
                  onClick={() => dispatchEditorCommand("copy")}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-label">Copy</span>
                  <span className="item-shortcut">Ctrl+C</span>
                </button>
                <button
                  className="menu-action-item"
                  onClick={() => dispatchEditorCommand("paste")}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-label">Paste</span>
                  <span className="item-shortcut">Ctrl+V</span>
                </button>

                <div className="menu-divider" />

                <button
                  className="menu-action-item"
                  onClick={() => dispatchEditorCommand("find")}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-label">Find</span>
                  <span className="item-shortcut">Ctrl+F</span>
                </button>
                <button
                  className="menu-action-item"
                  onClick={() => dispatchEditorCommand("replace")}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-label">Replace</span>
                  <span className="item-shortcut">Ctrl+H</span>
                </button>

                <div className="menu-divider" />

                <button
                  className="menu-action-item"
                  onClick={() => {
                    closeMenu();
                    onOpenSearch?.(false);
                  }}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-label">Find in Files</span>
                  <span className="item-shortcut">Ctrl+Shift+F</span>
                </button>
                <button
                  className="menu-action-item"
                  onClick={() => {
                    closeMenu();
                    onOpenSearch?.(true);
                  }}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-label">Replace in Files</span>
                  <span className="item-shortcut">Ctrl+Shift+H</span>
                </button>

                <div className="menu-divider" />

                <button
                  className="menu-action-item"
                  onClick={() => dispatchEditorCommand("comment-line")}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-label">Toggle Line Comment</span>
                  <span className="item-shortcut">Ctrl+/</span>
                </button>
                <button
                  className="menu-action-item"
                  onClick={() => dispatchEditorCommand("comment-block")}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-label">Toggle Block Comment</span>
                  <span className="item-shortcut">Shift+Alt+A</span>
                </button>

                <div className="menu-divider" />

                <button
                  className={`menu-action-item ${activeView === "writing" ? "active" : ""}`}
                  onClick={() => {
                    closeMenu();
                    onSelectView("writing");
                  }}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-icon"><IconPen size={14} /></span>
                  <span className="item-label">Open Manuscript Editor</span>
                  {activeView === "writing" && <span className="item-shortcut"><IconCheck size={12} /></span>}
                </button>
                <button
                  className={`menu-action-item ${activeView === "outline" ? "active" : ""}`}
                  onClick={() => {
                    closeMenu();
                    onSelectView("outline");
                  }}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-icon"><IconFileText size={14} /></span>
                  <span className="item-label">Open Research Outline</span>
                  {activeView === "outline" && <span className="item-shortcut"><IconCheck size={12} /></span>}
                </button>
                <div className="menu-divider" />
                <button
                  className="menu-action-item"
                  onClick={() => {
                    closeMenu();
                    clearActiveWorkflow();
                  }}
                  disabled={!activeWorkflow || isExecuting}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-icon"><IconRefresh size={14} /></span>
                  <span className="item-label">Reset / New Workflow Goal</span>
                </button>
                <button
                  className="menu-action-item"
                  onClick={() => {
                    closeMenu();
                    clearWorkflowError();
                    clearWorkspaceError();
                  }}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-icon"><IconTrash size={14} /></span>
                  <span className="item-label">Clear Error Notifications</span>
                </button>
              </div>
            )}
          </div>

          {/* VIEW MENU */}
          <div className="menu-item-wrapper">
            <button
              className={`menu-trigger-btn ${openMenu === "view" ? "active" : ""}`}
              onClick={() => handleMenuClick("view")}
              type="button"
            >
              View
            </button>
            {openMenu === "view" && (
              <div className="menu-dropdown-panel" role="menu">
                <button
                  className="menu-action-item"
                  onClick={() => {
                    closeMenu();
                    onToggleExplorer();
                  }}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-icon">{isExplorerOpen ? "☑" : "☐"}</span>
                  <span className="item-label">Left Workspace Explorer</span>
                  <span className="item-shortcut">Ctrl+B</span>
                </button>
                <button
                  className="menu-action-item"
                  onClick={() => {
                    closeMenu();
                    onToggleAgentPanel();
                  }}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-icon">{isAgentPanelOpen ? "☑" : "☐"}</span>
                  <span className="item-label">Right Agent Chat Pane</span>
                  <span className="item-shortcut">Ctrl+J</span>
                </button>
                <button
                  className="menu-action-item"
                  onClick={() => {
                    closeMenu();
                    onToggleStatusBar();
                  }}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-icon">{isStatusBarOpen ? "☑" : "☐"}</span>
                  <span className="item-label">Bottom Status Bar</span>
                </button>
                <div className="menu-divider" />
                <button
                  className={`menu-action-item ${activeView === "progress" ? "active" : ""}`}
                  onClick={() => {
                    closeMenu();
                    onSelectView("progress");
                  }}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-icon"><IconLayers size={14} /></span>
                  <span className="item-label">Workflow Progress & Execution</span>
                  {activeView === "progress" && <span className="item-shortcut"><IconCheck size={12} /></span>}
                </button>
                <button
                  className={`menu-action-item ${activeView === "search" ? "active" : ""}`}
                  onClick={() => {
                    closeMenu();
                    onSelectView("search");
                  }}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-icon"><IconSearch size={14} /></span>
                  <span className="item-label">Literature Search Results</span>
                  {activeView === "search" && <span className="item-shortcut"><IconCheck size={12} /></span>}
                </button>
                <button
                  className={`menu-action-item ${activeView === "review" ? "active" : ""}`}
                  onClick={() => {
                    closeMenu();
                    onSelectView("review");
                  }}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-icon"><IconBook size={14} /></span>
                  <span className="item-label">Literature Review Synthesis</span>
                  {activeView === "review" && <span className="item-shortcut"><IconCheck size={12} /></span>}
                </button>
                <button
                  className={`menu-action-item ${activeView === "gaps" ? "active" : ""}`}
                  onClick={() => {
                    closeMenu();
                    onSelectView("gaps");
                  }}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-icon"><IconLightbulb size={14} /></span>
                  <span className="item-label">Identified Research Gaps</span>
                  {activeView === "gaps" && <span className="item-shortcut"><IconCheck size={12} /></span>}
                </button>
                <button
                  className={`menu-action-item ${activeView === "analysis" ? "active" : ""}`}
                  onClick={() => {
                    closeMenu();
                    onSelectView("analysis");
                  }}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-icon"><IconFileText size={14} /></span>
                  <span className="item-label">Paper Analysis</span>
                  {activeView === "analysis" && <span className="item-shortcut"><IconCheck size={12} /></span>}
                </button>
                <button
                  className={`menu-action-item ${activeView === "outline" ? "active" : ""}`}
                  onClick={() => {
                    closeMenu();
                    onSelectView("outline");
                  }}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-icon"><IconLayers size={14} /></span>
                  <span className="item-label">Research Outline</span>
                  {activeView === "outline" && <span className="item-shortcut"><IconCheck size={12} /></span>}
                </button>
                <button
                  className={`menu-action-item ${activeView === "writing" ? "active" : ""}`}
                  onClick={() => {
                    closeMenu();
                    onSelectView("writing");
                  }}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-icon"><IconPen size={14} /></span>
                  <span className="item-label">Writing Editor</span>
                  {activeView === "writing" && <span className="item-shortcut"><IconCheck size={12} /></span>}
                </button>
                <button
                  className={`menu-action-item ${activeView === "citations" ? "active" : ""}`}
                  onClick={() => {
                    closeMenu();
                    onSelectView("citations");
                  }}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-icon"><IconBook size={14} /></span>
                  <span className="item-label">Citations</span>
                  {activeView === "citations" && <span className="item-shortcut"><IconCheck size={12} /></span>}
                </button>
                <button
                  className={`menu-action-item ${activeView === "evidence" ? "active" : ""}`}
                  onClick={() => {
                    closeMenu();
                    onSelectView("evidence");
                  }}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-icon"><IconInfo size={14} /></span>
                  <span className="item-label">Evidence & Sources</span>
                  {activeView === "evidence" && <span className="item-shortcut"><IconCheck size={12} /></span>}
                </button>
                <button
                  className={`menu-action-item ${activeView === "reviewer" ? "active" : ""}`}
                  onClick={() => {
                    closeMenu();
                    onSelectView("reviewer");
                  }}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-icon"><IconSparkles size={14} /></span>
                  <span className="item-label">Reviewer Simulation</span>
                  {activeView === "reviewer" && <span className="item-shortcut"><IconCheck size={12} /></span>}
                </button>
                <button
                  className={`menu-action-item ${activeView === "recommendations" ? "active" : ""}`}
                  onClick={() => {
                    closeMenu();
                    onSelectView("recommendations");
                  }}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-icon"><IconSparkles size={14} /></span>
                  <span className="item-label">Publication Recommendations</span>
                  {activeView === "recommendations" && <span className="item-shortcut"><IconCheck size={12} /></span>}
                </button>
              </div>
            )}
          </div>

          {/* TERMINAL MENU */}
          <div className="menu-item-wrapper">
            <button
              className={`menu-trigger-btn ${openMenu === "terminal" ? "active" : ""}`}
              onClick={() => handleMenuClick("terminal")}
              type="button"
            >
              Terminal
            </button>
            {openMenu === "terminal" && (
              <div className="menu-dropdown-panel" role="menu">
                <button
                  className="menu-action-item"
                  disabled
                  type="button"
                  role="menuitem"
                  title="Integrated Terminal is coming in Phase 12.2"
                >
                  <span className="item-icon"><IconTerminal size={14} /></span>
                  <span className="item-label">Integrated Terminal — Coming Soon</span>
                </button>
              </div>
            )}
          </div>

          {/* HELP MENU */}
          <div className="menu-item-wrapper">
            <button
              className={`menu-trigger-btn ${openMenu === "help" ? "active" : ""}`}
              onClick={() => handleMenuClick("help")}
              type="button"
            >
              Help
            </button>
            {openMenu === "help" && (
              <div className="menu-dropdown-panel" role="menu">
                <div className="menu-info-box">
                  <strong>Agentic AI Research Workbench</strong>
                  <p>Phase 12.1 Desktop Presentation Architecture</p>
                </div>
                <div className="menu-divider" />
                <div className="menu-info-box">
                  <span className="info-title">Execution Model:</span>
                  <code>Goal → Plan → Dynamic Selection → Execute → Observe → Evaluate</code>
                </div>
                <div className="menu-divider" />
                <div className="menu-info-box">
                  <span className="info-title">Keyboard Shortcuts:</span>
                  <div className="shortcuts-list">
                    <div className="shortcut-row">
                      <span>New Workspace</span>
                      <kbd>Ctrl+N</kbd>
                    </div>
                    <div className="shortcut-row">
                      <span>Save Active File</span>
                      <kbd>Ctrl+S</kbd>
                    </div>
                    <div className="shortcut-row">
                      <span>Toggle Explorer</span>
                      <kbd>Ctrl+B</kbd>
                    </div>
                    <div className="shortcut-row">
                      <span>Toggle Agent Pane</span>
                      <kbd>Ctrl+J</kbd>
                    </div>
                  </div>
                </div>
                <div className="menu-divider" />
                <button
                  className="menu-action-item"
                  onClick={() => {
                    closeMenu();
                    if (selectedWorkspace) onSelectView("workspace-config");
                  }}
                  disabled={!selectedWorkspace}
                  type="button"
                  role="menuitem"
                >
                  <span className="item-icon"><IconInfo size={14} /></span>
                  <span className="item-label">Workspace Isolation & Indexing Docs</span>
                </button>
              </div>
            )}
          </div>
        </nav>
      </div>

      {/* Center: Current Workspace Pill */}
      <div className="top-bar-center">
        {selectedWorkspace ? (
          <button
            className="workspace-chip"
            onClick={() => onSelectView("workspace-config")}
            title={`Active Workspace: ${selectedWorkspace.name} (${selectedWorkspace.root_path})`}
            type="button"
          >
            <IconFolder size={14} className="ws-chip-icon" />
            <span className="ws-chip-name">{selectedWorkspace.name}</span>
            <span className={`ws-status-badge status-${selectedWorkspace.status.toLowerCase()}`}>
              {selectedWorkspace.status}
            </span>
          </button>
        ) : (
          <button
            className="workspace-chip no-ws"
            onClick={() => onSelectView("workspaces-list")}
            type="button"
          >
            <IconWarning size={14} className="ws-chip-icon" />
            <span className="ws-chip-name">No Workspace Selected (Click to Select)</span>
          </button>
        )}
      </div>

      {/* Right: User Profile & Authentication */}
      <div className="top-bar-right">
        <div className="user-profile-badge" title="Authenticated Researcher Session">
          <span className="user-online-dot" />
          <span className="user-email-text">{userEmail || "Researcher"}</span>
        </div>

        <button
          onClick={logout}
          className="sign-out-btn"
          title="Sign out of research session"
          type="button"
        >
          Sign Out
        </button>
      </div>
    </header>
  );
};

