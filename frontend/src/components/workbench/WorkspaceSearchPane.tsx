import React, { useState, useRef, useEffect, useCallback } from "react";
import { useWorkspace } from "../../context/useWorkspace";
import { useAuth } from "../../auth/useAuth";
import { readFileContentApi } from "../../api/workspaces";
import { WorkbenchViewType } from "./TopMenuBar";
import { LoadingSpinner } from "../LoadingSpinner";
import {
  IconSearch,
  IconRefresh,
  IconChevronRight,
  IconChevronDown,
  IconChevronLeft,
  IconFileText,
  IconTrash,
  IconClose,
} from "../icons/SvgIcons";
import {
  SearchMatch,
  SearchFileResult,
  SearchOptions,
  flattenSearchableFiles,
  buildSearchRegex,
  replaceSingleOccurrenceInContent,
  replaceAllOccurrencesInContent,
  runConcurrentWorkspaceSearch,
} from "../../utils/workspaceSearch";

interface WorkspaceSearchPaneProps {
  isOpen: boolean;
  onToggle: () => void;
  onSelectView: (view: WorkbenchViewType) => void;
  initialFocusReplace?: boolean;
}

export const WorkspaceSearchPane: React.FC<WorkspaceSearchPaneProps> = ({
  onToggle,
  onSelectView,
  initialFocusReplace = false,
}) => {
  const { token } = useAuth();
  const {
    selectedWorkspace,
    fileTree,
    draftContents,
    updateDraft,
    saveFile,
    openFile,
    notify,
  } = useWorkspace();

  const [query, setQuery] = useState("");
  const [replaceText, setReplaceText] = useState("");
  const [isReplaceExpanded, setIsReplaceExpanded] = useState(initialFocusReplace);
  const [matchCase, setMatchCase] = useState(false);
  const [matchWholeWord, setMatchWholeWord] = useState(false);
  const [useRegex, setUseRegex] = useState(false);

  const [isSearching, setIsSearching] = useState(false);
  const [isReplacing, setIsReplacing] = useState(false);
  const [searchResults, setSearchResults] = useState<SearchFileResult[]>([]);
  const [totalMatchesCount, setTotalMatchesCount] = useState(0);
  const [unreadableFiles, setUnreadableFiles] = useState<string[]>([]);
  const [isTruncated, setIsTruncated] = useState(false);
  const [expandedFiles, setExpandedFiles] = useState<Record<string, boolean>>({});
  const [searchError, setSearchError] = useState<string | null>(null);
  const [hasSearched, setHasSearched] = useState(false);
  const [selectedMatch, setSelectedMatch] = useState<SearchMatch | null>(null);

  // Replace All confirmation modal
  const [isConfirmModalOpen, setIsConfirmModalOpen] = useState(false);

  const findInputRef = useRef<HTMLInputElement>(null);
  const replaceInputRef = useRef<HTMLInputElement>(null);

  // Execution identity to invalidate stale searches and cross-workspace leaks
  const searchExecutionIdRef = useRef<number>(0);
  const activeWorkspaceIdRef = useRef<string | null>(selectedWorkspace?.id ?? null);

  // Focus find or replace on mount or when triggered
  useEffect(() => {
    const timer = setTimeout(() => {
      if (initialFocusReplace) {
        setIsReplaceExpanded(true);
        replaceInputRef.current?.focus();
        replaceInputRef.current?.select();
      } else {
        findInputRef.current?.focus();
        findInputRef.current?.select();
      }
    }, 50);
    return () => clearTimeout(timer);
  }, [initialFocusReplace]);

  // Reset results and invalidate pending search when workspace changes
  useEffect(() => {
    activeWorkspaceIdRef.current = selectedWorkspace?.id ?? null;
    searchExecutionIdRef.current += 1;
    const timer = setTimeout(() => {
      setSearchResults([]);
      setTotalMatchesCount(0);
      setUnreadableFiles([]);
      setIsTruncated(false);
      setHasSearched(false);
      setSearchError(null);
      setIsSearching(false);
      setIsReplacing(false);
      setSelectedMatch(null);
    }, 0);
    return () => clearTimeout(timer);
  }, [selectedWorkspace?.id]);

  // Invalidate search on unmount
  useEffect(() => {
    return () => {
      searchExecutionIdRef.current += 1;
    };
  }, []);

  const executeSearchWithOptions = useCallback(
    async (optionsOverride?: Partial<SearchOptions>) => {
      const trimmedQuery = query;
      if (!trimmedQuery) {
        setSearchResults([]);
        setTotalMatchesCount(0);
        setUnreadableFiles([]);
        setIsTruncated(false);
        setHasSearched(false);
        setSearchError(null);
        setSelectedMatch(null);
        return;
      }

      if (!selectedWorkspace || !token) {
        setSearchError("No active workspace selected.");
        return;
      }

      const effectiveOptions: SearchOptions = {
        matchCase: optionsOverride?.matchCase ?? matchCase,
        matchWholeWord: optionsOverride?.matchWholeWord ?? matchWholeWord,
        useRegex: optionsOverride?.useRegex ?? useRegex,
      };

      const currentExecutionId = ++searchExecutionIdRef.current;
      const targetWorkspaceId = selectedWorkspace.id;

      setIsSearching(true);
      setSearchError(null);

      try {
        let regexPattern: RegExp;
        try {
          regexPattern = buildSearchRegex(trimmedQuery, effectiveOptions);
        } catch (e: unknown) {
          if (
            searchExecutionIdRef.current === currentExecutionId &&
            activeWorkspaceIdRef.current === targetWorkspaceId
          ) {
            const msg = e instanceof Error ? e.message : "Invalid regular expression";
            setSearchError(msg);
            setIsSearching(false);
          }
          return;
        }

        // Recursively flatten tree to include all nested files without depth truncation
        const candidateFiles = flattenSearchableFiles(fileTree);

        // Run bounded concurrent search (16 concurrent HTTP requests)
        const searchResult = await runConcurrentWorkspaceSearch({
          candidateFiles,
          regexPattern,
          draftContents,
          readFile: async (relPath: string) => {
            const data = await readFileContentApi(token, targetWorkspaceId, relPath);
            return data.content;
          },
          concurrencyLimit: 16,
          maxDisplayMatches: 20000,
          isCancelled: () =>
            searchExecutionIdRef.current !== currentExecutionId ||
            activeWorkspaceIdRef.current !== targetWorkspaceId,
        });

        if (
          searchExecutionIdRef.current === currentExecutionId &&
          activeWorkspaceIdRef.current === targetWorkspaceId
        ) {
          const newExpanded: Record<string, boolean> = {};
          for (const item of searchResult.fileResults) {
            newExpanded[item.relativePath] = true;
          }

          setSearchResults(searchResult.fileResults);
          setTotalMatchesCount(searchResult.totalMatchesCount);
          setUnreadableFiles(searchResult.unreadableFiles);
          setIsTruncated(searchResult.isTruncated);
          setExpandedFiles(newExpanded);
          setHasSearched(true);
        }
      } catch (err: unknown) {
        if (
          searchExecutionIdRef.current === currentExecutionId &&
          activeWorkspaceIdRef.current === targetWorkspaceId
        ) {
          const msg = err instanceof Error ? err.message : "Failed to search workspace files.";
          setSearchError(msg);
        }
      } finally {
        if (
          searchExecutionIdRef.current === currentExecutionId &&
          activeWorkspaceIdRef.current === targetWorkspaceId
        ) {
          setIsSearching(false);
        }
      }
    },
    [
      query,
      matchCase,
      matchWholeWord,
      useRegex,
      selectedWorkspace,
      token,
      fileTree,
      draftContents,
    ]
  );

  const executeSearch = useCallback(async () => {
    await executeSearchWithOptions();
  }, [executeSearchWithOptions]);

  const handleToggleMatchCase = () => {
    const nextVal = !matchCase;
    setMatchCase(nextVal);
    if (query) {
      void executeSearchWithOptions({ matchCase: nextVal });
    }
  };

  const handleToggleMatchWholeWord = () => {
    const nextVal = !matchWholeWord;
    setMatchWholeWord(nextVal);
    if (query) {
      void executeSearchWithOptions({ matchWholeWord: nextVal });
    }
  };

  const handleToggleUseRegex = () => {
    const nextVal = !useRegex;
    setUseRegex(nextVal);
    if (query) {
      void executeSearchWithOptions({ useRegex: nextVal });
    }
  };

  const handleFindKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter") {
      e.preventDefault();
      void executeSearch();
    }
  };

  const clearSearch = () => {
    setQuery("");
    setReplaceText("");
    setSearchResults([]);
    setTotalMatchesCount(0);
    setUnreadableFiles([]);
    setIsTruncated(false);
    setSearchError(null);
    setHasSearched(false);
    setSelectedMatch(null);
    findInputRef.current?.focus();
  };

  const toggleFileExpanded = (relPath: string) => {
    setExpandedFiles((prev) => ({
      ...prev,
      [relPath]: !prev[relPath],
    }));
  };

  const handleMatchClick = async (match: SearchMatch) => {
    setSelectedMatch(match);
    try {
      await openFile(match.relativePath);
      onSelectView("writing");
      // Trigger navigation event for Monaco with match length highlighting
      window.dispatchEvent(
        new CustomEvent("workbench:navigate-to-line", {
          detail: {
            path: match.relativePath,
            line: match.lineNumber,
            col: match.column,
            matchLength: match.matchLength,
            keepFocus: true,
          },
        })
      );
      // Focus the Replace input if replace bar is open
      if (isReplaceExpanded) {
        replaceInputRef.current?.focus();
        replaceInputRef.current?.select();
      }
    } catch {
      // Handled in context
    }
  };

  // Replace Single Selected Occurrence
  const executeReplaceSelected = async () => {
    if (!selectedMatch || !selectedWorkspace || !token) return;

    const targetWorkspaceId = selectedWorkspace.id;
    const match = selectedMatch;
    setIsReplacing(true);

    try {
      let content = "";
      if (draftContents[match.relativePath] !== undefined) {
        content = draftContents[match.relativePath];
      } else {
        const data = await readFileContentApi(token, targetWorkspaceId, match.relativePath);
        content = data.content;
      }

      if (activeWorkspaceIdRef.current !== targetWorkspaceId) return;

      const { updatedContent, success } = replaceSingleOccurrenceInContent(
        content,
        match,
        replaceText
      );

      if (!success) {
        notify(
          "The selected occurrence is no longer valid or has moved. Results refreshed.",
          "info"
        );
        setSelectedMatch(null);
        void executeSearch();
        return;
      }

      updateDraft(match.relativePath, updatedContent);
      await saveFile(match.relativePath, updatedContent);

      notify(`Replaced occurrence in '${match.relativePath}' (line ${match.lineNumber}).`, "success");
      setSelectedMatch(null);
      void executeSearch();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to replace occurrence.";
      notify(`Replace error: ${msg}`, "error");
    } finally {
      setIsReplacing(false);
    }
  };

  const handleReplaceKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter") {
      e.preventDefault();
      if (selectedMatch) {
        void executeReplaceSelected();
      }
    }
  };

  // Replace All in Files
  const promptReplaceAll = () => {
    if (totalMatchesCount === 0) return;
    setIsConfirmModalOpen(true);
  };

  const executeReplaceAll = async () => {
    setIsConfirmModalOpen(false);
    if (!selectedWorkspace || !token || searchResults.length === 0) return;

    const targetWorkspaceId = selectedWorkspace.id;
    setIsReplacing(true);
    let replacedFilesCount = 0;
    let replacedOccurrencesCount = 0;
    let skippedFilesCount = 0;
    const failedFiles: { path: string; error: string }[] = [];

    try {
      const regexPattern = buildSearchRegex(query, { matchCase, matchWholeWord, useRegex });

      for (const item of searchResults) {
        if (activeWorkspaceIdRef.current !== targetWorkspaceId) {
          break;
        }

        try {
          let content = "";
          if (draftContents[item.relativePath] !== undefined) {
            content = draftContents[item.relativePath];
          } else {
            const data = await readFileContentApi(token, targetWorkspaceId, item.relativePath);
            content = data.content;
          }

          if (activeWorkspaceIdRef.current !== targetWorkspaceId) {
            break;
          }

          const { updatedContent, replacedCount } = replaceAllOccurrencesInContent(
            content,
            regexPattern,
            replaceText
          );

          if (replacedCount === 0) {
            skippedFilesCount++;
            continue;
          }

          updateDraft(item.relativePath, updatedContent);
          await saveFile(item.relativePath, updatedContent);

          replacedFilesCount++;
          replacedOccurrencesCount += replacedCount;
        } catch (fileErr: unknown) {
          const errMsg = fileErr instanceof Error ? fileErr.message : "Failed to write file";
          failedFiles.push({ path: item.relativePath, error: errMsg });
        }
      }

      if (activeWorkspaceIdRef.current === targetWorkspaceId) {
        if (failedFiles.length === 0) {
          if (skippedFilesCount === 0) {
            notify(
              `Successfully replaced ${replacedOccurrencesCount} occurrence(s) across ${replacedFilesCount} file(s).`,
              "success"
            );
          } else {
            notify(
              `Replaced ${replacedOccurrencesCount} occurrence(s) across ${replacedFilesCount} file(s) (${skippedFilesCount} file(s) skipped — no longer matched).`,
              "success"
            );
          }
        } else {
          const failedNames = failedFiles.map((f) => f.path).slice(0, 3).join(", ");
          const moreCount = failedFiles.length > 3 ? ` and ${failedFiles.length - 3} more` : "";
          const msg = `Replaced in ${replacedFilesCount} file(s). ${failedFiles.length} file(s) failed (${failedNames}${moreCount}).${
            skippedFilesCount > 0 ? ` ${skippedFilesCount} file(s) skipped.` : ""
          }`;
          notify(msg, replacedFilesCount > 0 ? "info" : "error");
        }

        setSelectedMatch(null);
        void executeSearch();
      }
    } catch (err: unknown) {
      if (activeWorkspaceIdRef.current === targetWorkspaceId) {
        const msg = err instanceof Error ? err.message : "Failed to replace occurrences.";
        notify(`Replace in Files error: ${msg}`, "error");
      }
    } finally {
      if (activeWorkspaceIdRef.current === targetWorkspaceId) {
        setIsReplacing(false);
      }
    }
  };

  return (
    <div className="workbench-search-pane">
      {/* Search Header */}
      <div className="search-pane-header">
        <span className="search-pane-title">SEARCH</span>
        <div className="search-pane-actions">
          <button
            className="action-icon-btn"
            onClick={() => void executeSearch()}
            title="Refresh Search"
            type="button"
            disabled={isSearching || !query}
          >
            <IconRefresh size={14} />
          </button>
          <button
            className="action-icon-btn"
            onClick={clearSearch}
            title="Clear Search"
            type="button"
          >
            <IconTrash size={14} />
          </button>
          <button
            className="action-icon-btn"
            onClick={onToggle}
            title="Collapse Panel (Ctrl+B)"
            type="button"
          >
            <IconChevronLeft size={14} />
          </button>
        </div>
      </div>

      {/* Input Controls */}
      <div className="search-inputs-section">
        {/* Find Row */}
        <div className="search-input-row">
          <button
            className="replace-toggle-btn"
            onClick={() => setIsReplaceExpanded(!isReplaceExpanded)}
            title={isReplaceExpanded ? "Hide Replace" : "Show Replace"}
            type="button"
          >
            {isReplaceExpanded ? (
              <IconChevronDown size={14} />
            ) : (
              <IconChevronRight size={14} />
            )}
          </button>

          <div className="search-input-wrapper">
            <input
              ref={findInputRef}
              type="text"
              className="search-text-input"
              placeholder="Search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={handleFindKeyDown}
            />
            <div className="search-options-buttons">
              <button
                className={`option-btn ${matchCase ? "active" : ""}`}
                onClick={handleToggleMatchCase}
                title="Match Case (Alt+C)"
                type="button"
              >
                Aa
              </button>
              <button
                className={`option-btn ${matchWholeWord ? "active" : ""}`}
                onClick={handleToggleMatchWholeWord}
                title="Match Whole Word (Alt+W)"
                type="button"
              >
                ab
              </button>
              <button
                className={`option-btn ${useRegex ? "active" : ""}`}
                onClick={handleToggleUseRegex}
                title="Use Regular Expression (Alt+R)"
                type="button"
              >
                .*
              </button>
            </div>
          </div>
        </div>

        {/* Replace Row */}
        {isReplaceExpanded && (
          <div className="replace-input-row">
            <div className="replace-spacer" />
            <div className="replace-input-wrapper">
              <input
                ref={replaceInputRef}
                type="text"
                className="search-text-input"
                placeholder="Replace"
                value={replaceText}
                onChange={(e) => setReplaceText(e.target.value)}
                onKeyDown={handleReplaceKeyDown}
              />
              <div className="replace-action-buttons">
                <button
                  className="replace-single-action-btn"
                  onClick={() => void executeReplaceSelected()}
                  disabled={!selectedMatch || isReplacing}
                  title={
                    selectedMatch
                      ? `Replace selected occurrence in ${selectedMatch.relativePath}:${selectedMatch.lineNumber}`
                      : "Select an occurrence below to replace"
                  }
                  type="button"
                >
                  Replace
                </button>
                <button
                  className="replace-all-action-btn"
                  onClick={promptReplaceAll}
                  disabled={totalMatchesCount === 0 || isReplacing}
                  title="Replace All Occurrences (in all files)"
                  type="button"
                >
                  Replace All
                </button>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Error Banner */}
      {searchError && (
        <div className="search-error-banner" role="alert">
          <span>⚠️</span>
          <span>{searchError}</span>
        </div>
      )}

      {/* Results View */}
      <div className="search-results-viewport">
        {isSearching ? (
          <div className="search-loading-state">
            <LoadingSpinner size="small" label="Searching workspace..." />
          </div>
        ) : !hasSearched ? (
          <div className="search-empty-hint">
            <IconSearch size={24} className="empty-hint-icon" />
            <p>Type a search term and press Enter</p>
          </div>
        ) : searchResults.length === 0 ? (
          <div className="search-empty-hint">
            <p>No results found for "{query}"</p>
          </div>
        ) : (
          <div className="search-results-list">
            <div className="search-summary-bar">
              <span>
                {isTruncated ? "Showing first 20,000 matches — " : ""}
                {totalMatchesCount} result{totalMatchesCount !== 1 ? "s" : ""} in{" "}
                {searchResults.length} file{searchResults.length !== 1 ? "s" : ""}
              </span>
              {unreadableFiles.length > 0 && (
                <span
                  style={{ color: "var(--warning-color, #eab308)", marginLeft: "4px" }}
                  title={`Skipped unreadable files:\n${unreadableFiles.join("\n")}`}
                >
                  ({unreadableFiles.length} unreadable file{unreadableFiles.length !== 1 ? "s" : ""} skipped)
                </span>
              )}
            </div>

            {searchResults.map((fileResult) => {
              const isExpanded = Boolean(expandedFiles[fileResult.relativePath]);
              const filename =
                fileResult.relativePath.split("/").pop() || fileResult.relativePath;

              return (
                <div key={fileResult.relativePath} className="search-file-group">
                  <button
                    className="search-file-header"
                    onClick={() => toggleFileExpanded(fileResult.relativePath)}
                    type="button"
                  >
                    <span className="file-header-arrow">
                      {isExpanded ? (
                        <IconChevronDown size={12} />
                      ) : (
                        <IconChevronRight size={12} />
                      )}
                    </span>
                    <IconFileText size={14} className="file-icon" />
                    <span className="file-name-text">{filename}</span>
                    <span className="file-dir-path">
                      {fileResult.relativePath.substring(
                        0,
                        fileResult.relativePath.length - filename.length
                      )}
                    </span>
                    <span className="match-count-badge">
                      {fileResult.matches.length}
                    </span>
                  </button>

                  {isExpanded && (
                    <div className="search-file-matches">
                      {fileResult.matches.map((m) => {
                        const before = m.lineContent.substring(0, m.matchStart);
                        const matchText = m.lineContent.substring(
                          m.matchStart,
                          m.matchStart + m.matchLength
                        );
                        const after = m.lineContent.substring(
                          m.matchStart + m.matchLength
                        );
                        const isSelected = selectedMatch?.id === m.id;

                        return (
                          <div
                            key={m.id}
                            className={`search-match-row ${isSelected ? "selected" : ""}`}
                            onClick={() => void handleMatchClick(m)}
                            title={`${m.relativePath}:${m.lineNumber}:${m.column}`}
                          >
                            <span className="match-line-num">{m.lineNumber}</span>
                            <span className="match-line-snippet">
                              {before}
                              <mark className="match-highlight">{matchText}</mark>
                              {after}
                            </span>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Replace All Confirmation Dialog */}
      {isConfirmModalOpen && (
        <div
          className="modal-backdrop"
          onClick={() => setIsConfirmModalOpen(false)}
        >
          <div
            className="modal-card dialog-card"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="modal-header">
              <h2 className="modal-title">Confirm Replace in Files</h2>
              <button
                className="modal-close-btn"
                onClick={() => setIsConfirmModalOpen(false)}
                type="button"
                aria-label="Close"
              >
                <IconClose size={14} />
              </button>
            </div>
            <div className="modal-body dialog-body">
              <p>
                Are you sure you want to replace <strong>{totalMatchesCount}</strong>{" "}
                occurrence(s) of <code>"{query}"</code> with{" "}
                <code>"{replaceText}"</code> across{" "}
                <strong>{searchResults.length}</strong> file(s)?
              </p>
              <p className="field-help" style={{ marginTop: "8px" }}>
                Unsaved drafts will be updated and persisted to disk in the active
                workspace.
              </p>
            </div>
            <div className="modal-actions">
              <button
                type="button"
                className="button-secondary"
                onClick={() => setIsConfirmModalOpen(false)}
              >
                Cancel
              </button>
              <button
                type="button"
                className="button-primary"
                onClick={() => void executeReplaceAll()}
              >
                Replace All
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
