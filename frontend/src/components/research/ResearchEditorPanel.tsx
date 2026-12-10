import React, { useState, useRef, useCallback, useEffect } from "react";
import Editor, { OnMount } from "@monaco-editor/react";
import type { editor, IKeyboardEvent } from "monaco-editor/esm/vs/editor/editor.api";
import { useWorkspace } from "../../context/useWorkspace";
import {
  IconFileText,
  IconClose,
} from "../icons/SvgIcons";

export const ResearchEditorPanel: React.FC = () => {
  const {
    activeFile,
    openFiles,
    draftContents,
    updateDraft,
    saveFile,
    closeFile,
    openFile,
    selectedWorkspace,
  } = useWorkspace();

  const [saveStatus, setSaveStatus] = useState<string | null>(null);
  const [cursorPos, setCursorPos] = useState({ line: 1, col: 1 });

  const editorRef = useRef<editor.IStandaloneCodeEditor | null>(null);
  const activeFileRef = useRef(activeFile);
  const draftContentsRef = useRef(draftContents);
  const openFilesRef = useRef(openFiles);
  const handleSaveRef = useRef<(explicitPath?: string) => Promise<void>>(() => Promise.resolve());
  const saveStatusTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const activePath = activeFile?.relative_path || "";
  const activeFileContent = activeFile
    ? (draftContents[activePath] ?? activeFile.content)
    : "";

  const isDirty = Boolean(
    activeFile &&
      draftContents[activePath] !== undefined &&
      draftContents[activePath] !== activeFile.content
  );

  const handleContentChange = (newContent: string) => {
    const currentActivePath = activeFileRef.current?.relative_path;
    if (!currentActivePath) return;
    updateDraft(currentActivePath, newContent);
  };

  const handleSave = useCallback(
    async (explicitPath?: string) => {
      const targetPath = explicitPath || activeFileRef.current?.relative_path;
      if (!targetPath) return;

      const currentDrafts = draftContentsRef.current;
      const currentOpenFiles = openFilesRef.current;
      const targetOpenFile = currentOpenFiles.find((f) => f.relative_path === targetPath);

      const contentToSave =
        currentDrafts[targetPath] !== undefined
          ? currentDrafts[targetPath]
          : targetOpenFile?.content ??
            (activeFileRef.current?.relative_path === targetPath
              ? activeFileRef.current.content
              : "");

      try {
        await saveFile(targetPath, contentToSave);

        setSaveStatus("Saved to disk");
        if (saveStatusTimeoutRef.current) {
          clearTimeout(saveStatusTimeoutRef.current);
        }
        saveStatusTimeoutRef.current = setTimeout(() => {
          setSaveStatus(null);
        }, 3000);
      } catch {
        setSaveStatus("Error saving file");
      }
    },
    [saveFile]
  );

  // Synchronize mutable refs after render commit to satisfy react-hooks/refs rule
  useEffect(() => {
    activeFileRef.current = activeFile;
    draftContentsRef.current = draftContents;
    openFilesRef.current = openFiles;
    handleSaveRef.current = handleSave;
  });

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") {
        e.preventDefault();
        e.stopPropagation();
        void handleSaveRef.current();
      }
    };

    const handleEditorCommand = (e: Event) => {
      const customEvent = e as CustomEvent<string>;
      const monacoEditor = editorRef.current;
      if (!monacoEditor) return;
      monacoEditor.focus();
      switch (customEvent.detail) {
        case "undo":
          monacoEditor.trigger("menu", "undo", null);
          break;
        case "redo":
          monacoEditor.trigger("menu", "redo", null);
          break;
        case "find":
          monacoEditor.trigger("menu", "actions.find", null);
          break;
        case "replace":
          monacoEditor.trigger("menu", "editor.action.startFindReplaceAction", null);
          break;
        case "comment-line":
          monacoEditor.trigger("menu", "editor.action.commentLine", null);
          break;
        case "comment-block":
          monacoEditor.trigger("menu", "editor.action.blockComment", null);
          break;
        case "cut":
          document.execCommand("cut");
          break;
        case "copy":
          document.execCommand("copy");
          break;
        case "paste":
          if (navigator.clipboard?.readText) {
            navigator.clipboard
              .readText()
              .then((text) => {
                if (text) {
                  monacoEditor.trigger("keyboard", "type", { text });
                }
              })
              .catch(() => {
                document.execCommand("paste");
              });
          } else {
            document.execCommand("paste");
          }
          break;
      }
    };

    const handleNavigateToLine = (e: Event) => {
      const customEvent = e as CustomEvent<{
        path: string;
        line: number;
        col?: number;
        matchLength?: number;
        keepFocus?: boolean;
      }>;
      const monacoEditor = editorRef.current;
      if (!monacoEditor || !customEvent.detail) return;
      if (activeFileRef.current?.relative_path === customEvent.detail.path) {
        const line = customEvent.detail.line;
        const col = customEvent.detail.col || 1;
        const matchLength = customEvent.detail.matchLength || 0;

        monacoEditor.revealLineInCenter(line);
        if (matchLength > 0) {
          monacoEditor.setSelection({
            startLineNumber: line,
            startColumn: col,
            endLineNumber: line,
            endColumn: col + matchLength,
          });
        } else {
          monacoEditor.setPosition({
            lineNumber: line,
            column: col,
          });
        }
        if (!customEvent.detail.keepFocus) {
          monacoEditor.focus();
        }
      }
    };

    window.addEventListener("keydown", handleKeyDown, true);
    window.addEventListener("workbench:editor-command", handleEditorCommand);
    window.addEventListener("workbench:navigate-to-line", handleNavigateToLine);

    return () => {
      window.removeEventListener("keydown", handleKeyDown, true);
      window.removeEventListener("workbench:editor-command", handleEditorCommand);
      window.removeEventListener("workbench:navigate-to-line", handleNavigateToLine);
      if (saveStatusTimeoutRef.current) {
        clearTimeout(saveStatusTimeoutRef.current);
      }
    };
  }, []);

  const handleCloseTab = (relPath: string) => {
    const file = openFiles.find((f) => f.relative_path === relPath);
    const draft = draftContents[relPath];
    const fileIsDirty = file && draft !== undefined && draft !== file.content;

    if (fileIsDirty) {
      const filename = relPath.split("/").pop() || relPath;
      const confirmClose = window.confirm(
        `"${filename}" has unsaved changes.\nDo you want to close it and discard your changes?`
      );
      if (!confirmClose) return;
    }

    closeFile(relPath);
  };

  const handleEditorMount: OnMount = (monacoEditor, monaco) => {
    editorRef.current = monacoEditor;

    // Register Ctrl+S / Cmd+S save command inside Monaco
    monacoEditor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyS, () => {
      void handleSaveRef.current();
    });

    // Also prevent default browser Save action on Monaco keydown
    monacoEditor.onKeyDown((e: IKeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.keyCode === monaco.KeyCode.KeyS) {
        e.preventDefault();
        e.stopPropagation();
        void handleSaveRef.current();
      }
    });

    // Update cursor line & column on position change
    monacoEditor.onDidChangeCursorPosition((e: editor.ICursorPositionChangedEvent) => {
      if (e?.position) {
        setCursorPos({ line: e.position.lineNumber, col: e.position.column });
      }
    });
  };

  const getMonacoLanguage = (path: string): string => {
    const ext = path.split(".").pop()?.toLowerCase();
    switch (ext) {
      case "py":
        return "python";
      case "ts":
      case "tsx":
        return "typescript";
      case "js":
      case "jsx":
        return "javascript";
      case "json":
        return "json";
      case "md":
        return "markdown";
      case "html":
        return "html";
      case "css":
      case "scss":
      case "less":
        return "css";
      case "yaml":
      case "yml":
        return "yaml";
      case "rs":
        return "rust";
      case "go":
        return "go";
      case "cpp":
      case "c":
      case "h":
      case "hpp":
        return "cpp";
      case "sql":
        return "sql";
      case "sh":
      case "bash":
        return "shell";
      case "ini":
      case "toml":
        return "ini";
      case "tex":
        return "latex";
      case "txt":
      default:
        return "plaintext";
    }
  };

  const getDisplayLanguageName = (path: string): string => {
    const ext = path.split(".").pop()?.toLowerCase();
    switch (ext) {
      case "py":
        return "Python";
      case "ts":
        return "TypeScript";
      case "tsx":
        return "TypeScript React";
      case "js":
        return "JavaScript";
      case "jsx":
        return "JavaScript React";
      case "json":
        return "JSON";
      case "md":
        return "Markdown";
      case "html":
        return "HTML";
      case "css":
        return "CSS";
      case "yaml":
      case "yml":
        return "YAML";
      case "rs":
        return "Rust";
      case "go":
        return "Go";
      case "cpp":
      case "c":
        return "C/C++";
      case "sql":
        return "SQL";
      case "sh":
      case "bash":
        return "Shell";
      case "toml":
        return "TOML";
      case "tex":
        return "LaTeX";
      case "txt":
        return "Plain Text";
      default:
        return "Plain Text";
    }
  };

  if (!activeFile && openFiles.length === 0) {
    return null;
  }

  return (
    <div className="ide-editor-container">
      {/* OPEN FILES TAB STRIP */}
      <div className="editor-tabs-header">
        <div className="tabs-scroller">
          {openFiles.map((file) => {
            const isActive = activeFile?.relative_path === file.relative_path;
            const filename = file.relative_path.split("/").pop() || file.relative_path;
            const draft = draftContents[file.relative_path];
            const fileIsDirty = draft !== undefined && draft !== file.content;

            return (
              <div
                key={file.relative_path}
                className={`editor-tab-item ${isActive ? "active" : ""}`}
                onClick={() => void openFile(file.relative_path)}
                title={file.relative_path}
              >
                <IconFileText size={14} className="tab-file-icon" />
                <span className="tab-file-name">{filename}</span>
                {fileIsDirty && <span className="tab-dirty-indicator" title="Unsaved changes">●</span>}
                <button
                  className="tab-close-btn"
                  onClick={(e) => {
                    e.stopPropagation();
                    handleCloseTab(file.relative_path);
                  }}
                  type="button"
                  title="Close tab"
                >
                  <IconClose size={12} />
                </button>
              </div>
            );
          })}
        </div>
      </div>

      {activeFile ? (
        <div className="ide-editor-workspace">
          {/* SIMPLIFIED BREADCRUMB HEADER (No redundant Save/Close buttons) */}
          <div className="editor-breadcrumb-bar">
            <div className="breadcrumb-path">
              <span className="ws-name">{selectedWorkspace?.name || "Workspace"}</span>
              <span className="sep">/</span>
              <span className="file-path">{activeFile.relative_path}</span>
            </div>
            <div className="editor-header-meta">
              {saveStatus ? (
                <span className={`editor-save-status ${saveStatus.includes("Error") ? "error" : "success"}`}>
                  {saveStatus}
                </span>
              ) : isDirty ? (
                <span className="editor-save-status dirty-text">● Unsaved (Ctrl+S to save)</span>
              ) : (
                <span className="editor-save-status saved-text">Saved</span>
              )}
            </div>
          </div>

          {/* MONACO CODE EDITOR SURFACE WITH FULL SYNTAX HIGHLIGHTING */}
          <div className="editor-code-viewport">
            <Editor
              height="100%"
              width="100%"
              path={activeFile.relative_path}
              language={getMonacoLanguage(activeFile.relative_path)}
              value={activeFileContent}
              onChange={(value) => handleContentChange(value || "")}
              onMount={handleEditorMount}
              theme="vs-dark"
              options={{
                fontSize: 13,
                fontFamily: '"SFMono-Regular", Consolas, "Liberation Mono", Menlo, Courier, monospace',
                lineNumbers: "on",
                minimap: { enabled: false },
                scrollBeyondLastLine: false,
                wordWrap: "on",
                tabSize: 4,
                automaticLayout: true,
                padding: { top: 8, bottom: 8 },
                renderLineHighlight: "line",
                cursorBlinking: "smooth",
                smoothScrolling: true,
              }}
            />
          </div>

          {/* IDE EDITOR FOOTER STATUS BAR */}
          <div className="editor-status-footer">
            <div className="footer-left">
              <span>Ln {cursorPos.line}, Col {cursorPos.col}</span>
              <span className="sep">|</span>
              <span>Spaces: 4</span>
              <span className="sep">|</span>
              <span>UTF-8</span>
              <span className="sep">|</span>
              <span>{getDisplayLanguageName(activeFile.relative_path)}</span>
            </div>
            <div className="footer-right">
              {isDirty ? (
                <span className="dirty-badge">● Unsaved changes</span>
              ) : (
                <span className="saved-badge">Saved to disk</span>
              )}
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
};
