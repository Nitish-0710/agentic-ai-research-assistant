import React, { useState, useRef, useEffect } from "react";
import { useWorkspace } from "../../context/useWorkspace";

export const WorkspaceSelector: React.FC = () => {
  const {
    workspaces,
    selectedWorkspace,
    selectWorkspace,
    openCreateModal,
  } = useWorkspace();
  const [isOpen, setIsOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  // Close dropdown on outside click
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (
        dropdownRef.current &&
        !dropdownRef.current.contains(event.target as Node)
      ) {
        setIsOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
    };
  }, []);

  return (
    <div className="workspace-selector-container" ref={dropdownRef}>
      <button
        className="workspace-selector-trigger"
        onClick={() => setIsOpen(!isOpen)}
        type="button"
        aria-expanded={isOpen}
      >
        <span className="ws-icon">📂</span>
        <span className="ws-name">
          {selectedWorkspace ? selectedWorkspace.name : "Select Workspace..."}
        </span>
        {selectedWorkspace && (
          <span
            className={`ws-status-badge status-${selectedWorkspace.status.toLowerCase()}`}
          >
            {selectedWorkspace.status}
          </span>
        )}
        <span className="dropdown-caret">▾</span>
      </button>

      {isOpen && (
        <div className="workspace-dropdown-menu">
          <div className="menu-header">
            <span>Research Workspaces ({workspaces.length})</span>
          </div>

          <div className="menu-list">
            {workspaces.length === 0 ? (
              <div className="menu-empty">No workspaces found</div>
            ) : (
              workspaces.map((ws) => {
                const isSelected = selectedWorkspace?.id === ws.id;
                return (
                  <button
                    key={ws.id}
                    className={`menu-item ${isSelected ? "active" : ""}`}
                    onClick={() => {
                      selectWorkspace(ws);
                      setIsOpen(false);
                    }}
                    type="button"
                  >
                    <div className="menu-item-info">
                      <span className="item-title">{ws.name}</span>
                      <span className="item-path">{ws.root_path}</span>
                    </div>
                    <span
                      className={`ws-status-badge status-${ws.status.toLowerCase()}`}
                    >
                      {ws.status}
                    </span>
                  </button>
                );
              })
            )}
          </div>

          <div className="menu-footer">
            <button
              className="create-ws-btn"
              onClick={() => {
                setIsOpen(false);
                openCreateModal();
              }}
              type="button"
            >
              <span>+</span> New Research Workspace
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
