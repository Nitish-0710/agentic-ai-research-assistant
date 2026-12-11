import React, { useEffect, useMemo, useRef, useState } from "react";
import { exportWorkflowApi } from "../../api/workflows";
import { useAuth } from "../../auth/useAuth";
import { useWorkflow } from "../../context/useWorkflow";
import { useWorkspace } from "../../context/useWorkspace";
import { AgentResultItem } from "../../types/workflow";
import { LoadingSpinner } from "../LoadingSpinner";
import { RichText } from "./RichText";
import {
  IconChevronRight,
  IconClose,
  IconFolder,
  IconList,
  IconPlus,
  IconSearch,
  IconSend,
  IconSparkles,
  IconTrash,
  IconUser,
  IconWarning,
} from "../icons/SvgIcons";

interface AgentPanelProps {
  isOpen: boolean;
  onToggle: () => void;
}

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  senderLabel: string;
  content: string;
  /** shown as a short list with abstracts folded away; content keeps it all */
  papers?: Array<Record<string, unknown>>;
  /** command output and what the user typed are shown exactly as written */
  verbatim?: boolean;
}

const AGENT_LABELS: Record<string, string> = {
  codebase_analysis_agent: "Codebase Analysis",
  workspace_execution_tool: "Command Output",
  literature_search_agent: "Literature Search",
  paper_analysis_agent: "Paper Analysis",
  literature_review_agent: "Literature Review",
  research_gap_agent: "Research Gaps",
  outline_agent: "Outline",
  writing_agent: "Draft",
  citation_agent: "Citations",
  reviewer_agent: "Peer Review",
  conference_agent: "Conference Recommendations",
  journal_agent: "Journal Recommendations",
};

function paperHeading(p: Record<string, unknown>): string {
  const title = typeof p.title === "string" ? p.title : "Untitled Paper";
  const year = p.year ? ` (${p.year})` : "";
  const authors = Array.isArray(p.authors) ? p.authors.slice(0, 3).join(", ") : "";
  return `${title}${year}${authors ? ` — ${authors}` : ""}`;
}

function formatAgentOutput(item: AgentResultItem): string {
  if (item.error) {
    return `Error: ${item.error}`;
  }

  const res = item.result || {};

  if (item.agent_id === "literature_search_agent" && Array.isArray(res.papers)) {
    const papers = res.papers as Array<Record<string, unknown>>;
    if (papers.length === 0) {
      return "No papers were found for this query.";
    }
    return papers
      .map((p, idx) => {
        const abstract =
          typeof p.abstract === "string" ? `\n   ${p.abstract}` : "";
        return `${idx + 1}. ${paperHeading(p)}${abstract}`;
      })
      .join("\n\n");
  }

  const textCandidates = [
    res.written_text,
    res.content,
    res.draft,
    res.text,
    res.review,
    res.synthesis,
    res.analysis,
    res.gap_analysis,
    res.outline,
    res.formatted_citations,
    res.formatted_text,
    res.reviewer_comments,
    res.recommendation_explanation,
  ];

  for (const candidate of textCandidates) {
    if (typeof candidate === "string" && candidate.trim()) {
      return candidate.trim();
    }
  }

  if (typeof res.command === "string" && res.command.trim()) {
    const exitCode = res.exit_code !== undefined ? ` (exit ${String(res.exit_code)})` : "";
    const stdout = typeof res.stdout === "string" && res.stdout.trim() ? `\n\n${res.stdout.trim()}` : "";
    const stderr = typeof res.stderr === "string" && res.stderr.trim() ? `\n\n[stderr]\n${res.stderr.trim()}` : "";
    return `$ ${res.command}${exitCode}${stdout}${stderr}`;
  }

  if (Array.isArray(res.reference_entries) && res.reference_entries.length > 0) {
    return res.reference_entries.join("\n");
  }

  return "Completed.";
}

function workflowToMessages(
  workflowId: string,
  goal: string,
  results: AgentResultItem[]
): ChatMessage[] {
  return [
    {
      id: `${workflowId}-user`,
      role: "user",
      senderLabel: "You",
      content: goal,
    },
    // each accepted change shows the request that caused it
    ...results.flatMap((r): ChatMessage[] => {
      const reply: ChatMessage = {
        id: `${workflowId}-${r.execution_id}`,
        role: "assistant",
        senderLabel: AGENT_LABELS[r.agent_id] || "Research Assistant",
        content: formatAgentOutput(r),
        verbatim: typeof r.result?.command === "string",
        papers:
          r.agent_id === "literature_search_agent" && !r.error &&
          Array.isArray(r.result?.papers) && r.result.papers.length > 0
            ? (r.result.papers as Array<Record<string, unknown>>)
            : undefined,
      };
      const request = r.result?.instruction;
      return typeof request === "string"
        ? [
            { id: `${reply.id}-user`, role: "user", senderLabel: "You", content: request },
            reply,
          ]
        : [reply];
    }),
  ];
}

const MessageBody: React.FC<{ message: ChatMessage }> = ({ message }) => {
  if (message.papers) {
    return (
      <>
        <div>{message.papers.length} papers found</div>
        <ol className="paper-list">
          {message.papers.map((p, i) => (
            <li key={i}>
              {paperHeading(p)}
              {typeof p.abstract === "string" && p.abstract && (
                <details>
                  <summary>Show abstract</summary>
                  {p.abstract}
                </details>
              )}
            </li>
          ))}
        </ol>
      </>
    );
  }
  return message.verbatim || message.role === "user" ? (
    <div className="chat-prewrap">{message.content}</div>
  ) : (
    <RichText text={message.content} />
  );
};

export const AgentPanel: React.FC<AgentPanelProps> = ({ isOpen, onToggle }) => {
  const {
    activeWorkflow,
    workflowList,
    isExecuting,
    workflowError,
    createWorkflow,
    executeWorkflow,
    pauseWorkflow,
    resumeWorkflow,
    cancelWorkflow,
    reviseDraft,
    resolveRevision,
    fetchWorkflows,
    selectWorkflow,
    deleteWorkflow,
    clearWorkflowError,
    clearActiveWorkflow,
  } = useWorkflow();

  const { selectedWorkspace, fetchFileTree } = useWorkspace();
  const { token } = useAuth();

  const [isExporting, setIsExporting] = useState(false);
  // remembers which chat the message belongs to
  const [exportNote, setExportNote] = useState<{ id: string; text: string } | null>(
    null
  );

  const hasDraft = Boolean(
    activeWorkflow?.agent_results?.some(
      (r) => r.agent_id === "writing_agent" && !r.error
    )
  );

  // the instruction being worked on, while the model rewrites
  const [revising, setRevising] = useState<string | null>(null);

  // once there is a finished draft, messages change it instead of starting over
  const canRevise =
    hasDraft &&
    (activeWorkflow?.status === "COMPLETED" || activeWorkflow?.status === "FAILED");
  const proposal = activeWorkflow?.pending_revision;
  const isBusy = isExecuting || revising !== null;

  const handleExport = async () => {
    if (!token || !activeWorkflow) return;
    const id = activeWorkflow.workflow_id;
    setIsExporting(true);
    setExportNote(null);
    try {
      const { files } = await exportWorkflowApi(token, id);
      setExportNote({ id, text: `Saved:\n${files.join("\n")}` });
      void fetchFileTree();
    } catch (err: unknown) {
      const reason = err instanceof Error ? err.message : "Export failed.";
      setExportNote({ id, text: `Could not export: ${reason}` });
    } finally {
      setIsExporting(false);
    }
  };

  const [promptText, setPromptText] = useState("");
  const [pastMessages, setPastMessages] = useState<ChatMessage[]>([]);
  const [pendingPrompt, setPendingPrompt] = useState<string | null>(null);
  const [copiedMsgId, setCopiedMsgId] = useState<string | null>(null);

  // Search, Accordion, and Chat History UI states
  const [isSearchOpen, setIsSearchOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [isHistoryOpen, setIsHistoryOpen] = useState(false);
  const [collapsedIds, setCollapsedIds] = useState<Record<string, boolean>>({});

  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  const handleCopyMessage = async (msgId: string, content: string) => {
    try {
      await navigator.clipboard.writeText(content);
      setCopiedMsgId(msgId);
      setTimeout(() => {
        setCopiedMsgId((prev) => (prev === msgId ? null : prev));
      }, 1500);
    } catch {
      // Clipboard API unavailable
    }
  };

  const toggleAccordion = (msgId: string) => {
    setCollapsedIds((prev) => ({
      ...prev,
      [msgId]: !prev[msgId],
    }));
  };

  const chatHistory = useMemo<ChatMessage[]>(() => {
    const currentMsgs = activeWorkflow
      ? workflowToMessages(
          activeWorkflow.workflow_id,
          activeWorkflow.goal,
          activeWorkflow.agent_results || []
        )
      : [];

    const combined = [...pastMessages];
    const seen = new Set(combined.map((m) => m.id));
    for (const msg of currentMsgs) {
      if (!seen.has(msg.id)) {
        combined.push(msg);
        seen.add(msg.id);
      }
    }

    if (pendingPrompt && (!activeWorkflow || activeWorkflow.goal !== pendingPrompt)) {
      combined.push({
        id: "pending-user-prompt",
        role: "user",
        senderLabel: "You",
        content: pendingPrompt,
      });
    }

    return combined;
  }, [pastMessages, activeWorkflow, pendingPrompt]);

  const filteredMessages = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return chatHistory;
    return chatHistory.filter(
      (m) =>
        m.content.toLowerCase().includes(q) ||
        m.senderLabel.toLowerCase().includes(q)
    );
  }, [chatHistory, searchQuery]);

  const filteredChats = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return workflowList;
    return workflowList.filter(
      (w) =>
        w.goal.toLowerCase().includes(q) ||
        w.status.toLowerCase().includes(q)
    );
  }, [workflowList, searchQuery]);

  useEffect(() => {
    if (!isHistoryOpen) {
      messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    }
  }, [chatHistory.length, isExecuting, isHistoryOpen, revising, proposal]);

  if (!isOpen) {
    return (
      <div className="workbench-agent-panel-collapsed">
        <button
          className="agent-expand-btn"
          onClick={onToggle}
          title="Expand Agent Chat (Ctrl+J)"
          type="button"
          aria-label="Expand Agent Chat"
        >
          <IconSparkles size={18} className="expand-icon" />
          <span className="vertical-label">AGENT</span>
          {isExecuting && <span className="running-dot-pulse" />}
        </button>
      </div>
    );
  }

  const handleNewChat = () => {
    clearActiveWorkflow();
    setPastMessages([]);
    setPendingPrompt(null);
    setIsHistoryOpen(false);
    clearWorkflowError();
  };

  const handleToggleHistory = () => {
    const next = !isHistoryOpen;
    setIsHistoryOpen(next);
    if (next) {
      void fetchWorkflows();
    }
  };

  const handleSelectChat = async (workflowId: string) => {
    setPastMessages([]);
    setPendingPrompt(null);
    setIsHistoryOpen(false);
    await selectWorkflow(workflowId);
  };

  const handleSubmitGoal = async () => {
    const goal = promptText.trim();
    if (!goal || isBusy || !selectedWorkspace) return;

    clearWorkflowError();
    setPromptText("");
    setIsHistoryOpen(false);

    if (canRevise) {
      setRevising(goal);
      const proposed = await reviseDraft(goal);
      setRevising(null);
      if (!proposed) setPromptText(goal); // keep the text so it can be reworded
      return;
    }

    if (activeWorkflow) {
      const snapshot = workflowToMessages(
        activeWorkflow.workflow_id,
        activeWorkflow.goal,
        activeWorkflow.agent_results || []
      );
      setPastMessages((prev) => {
        const seen = new Set(prev.map((m) => m.id));
        const next = [...prev];
        for (const m of snapshot) {
          if (!seen.has(m.id)) {
            next.push(m);
            seen.add(m.id);
          }
        }
        return next;
      });
    }

    setPendingPrompt(goal);

    try {
      const created = await createWorkflow(goal);
      setPendingPrompt(null);
      if (created?.workflow_id) {
        await executeWorkflow(undefined, created.workflow_id);
      }
    } catch {
      setPendingPrompt(null);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      void handleSubmitGoal();
    }
  };

  return (
    <aside className="workbench-agent-panel" aria-label="Agent Chat">
      {/* Header */}
      <div className="agent-panel-header">
        <div className="header-title-group">
          <IconSparkles size={18} className="runtime-icon" />
          <div className="title-text-wrap">
            <span className="panel-title">Agent</span>
            <span className="panel-subtitle">
              {isHistoryOpen ? "All Chats" : "Research Chat"}
            </span>
          </div>
        </div>

        <div className="header-actions">
          <button
            className={`action-icon-btn ${isSearchOpen ? "active-filter-btn" : ""}`}
            onClick={() => {
              setIsSearchOpen((prev) => !prev);
              if (isSearchOpen) setSearchQuery("");
            }}
            title="Search in Agent Panel"
            type="button"
            aria-label="Search in Agent Panel"
          >
            <IconSearch size={14} />
          </button>

          <button
            className={`action-icon-btn ${isHistoryOpen ? "active-filter-btn" : ""}`}
            onClick={handleToggleHistory}
            title="Chat History"
            type="button"
            aria-label="Chat History"
          >
            <IconList size={14} />
          </button>

          <button
            className="action-icon-btn"
            onClick={handleNewChat}
            disabled={isExecuting}
            title="New Chat"
            type="button"
            aria-label="New Chat"
          >
            <IconPlus size={14} />
          </button>

          <button
            className="action-icon-btn collapse-btn"
            onClick={onToggle}
            title="Collapse Agent Pane (Ctrl+J)"
            type="button"
            aria-label="Collapse Agent Pane"
          >
            <IconChevronRight size={14} />
          </button>
        </div>
      </div>

      {/* Workspace Scope */}
      <div className="agent-scope-bar">
        <IconFolder size={14} className="scope-icon" />
        <span className="scope-label">Workspace:</span>
        <strong className="scope-val" title={selectedWorkspace?.root_path || "None"}>
          {selectedWorkspace?.name || "None"}
        </strong>
      </div>

      {/* Optional Search Bar */}
      {isSearchOpen && (
        <div className="agent-search-bar" style={{ padding: "6px 10px", borderBottom: "1px solid var(--border-color)" }}>
          <input
            type="text"
            className="form-input"
            style={{ width: "100%", padding: "4px 8px", fontSize: "0.8rem" }}
            placeholder={
              isHistoryOpen ? "Search chats..." : "Search agent responses..."
            }
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            autoFocus
          />
        </div>
      )}

      {/* Body: Either Chat History List OR Active Chat */}
      <div className="agent-panel-body-scrollable">
        {workflowError && (
          <div className="agent-error-banner">
            <div className="error-title">
              <span className="error-label-wrap">
                <IconWarning size={16} /> Error
              </span>
              <button
                className="error-dismiss-btn"
                onClick={clearWorkflowError}
                type="button"
              >
                <IconClose size={14} />
              </button>
            </div>
            <p className="error-body">{workflowError}</p>
          </div>
        )}

        {isHistoryOpen ? (
          <div className="agent-history-list" style={{ display: "flex", flexDirection: "column", gap: 6, padding: 8 }}>
            {filteredChats.length === 0 ? (
              <div className="empty-agent-state">
                <p>No chats found for this workspace.</p>
              </div>
            ) : (
              filteredChats.map((wf) => {
                const isActive = activeWorkflow?.workflow_id === wf.workflow_id;
                return (
                  <div
                    key={wf.workflow_id}
                    className={`stream-message ${isActive ? "message-user" : "message-assistant"}`}
                    style={{
                      display: "flex",
                      flexDirection: "row",
                      alignItems: "center",
                      justifyContent: "space-between",
                      gap: 8,
                      cursor: "pointer",
                      padding: "8px 10px",
                    }}
                    onClick={() => void handleSelectChat(wf.workflow_id)}
                  >
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <div
                        style={{
                          fontSize: "0.82rem",
                          fontWeight: 500,
                          overflow: "hidden",
                          textOverflow: "ellipsis",
                          whiteSpace: "nowrap",
                        }}
                        title={wf.goal}
                      >
                        {wf.goal}
                      </div>
                      <div style={{ fontSize: "0.7rem", opacity: 0.7 }}>
                        {wf.status}
                      </div>
                    </div>
                    <button
                      type="button"
                      className="action-icon-btn"
                      title="Delete Chat"
                      aria-label="Delete Chat"
                      onClick={(e) => {
                        e.stopPropagation();
                        void deleteWorkflow(wf.workflow_id);
                      }}
                    >
                      <IconTrash size={13} />
                    </button>
                  </div>
                );
              })
            )}
          </div>
        ) : (
          <div className="agent-trajectory-stream">
            {filteredMessages.length === 0 && !isExecuting ? (
              <div className="empty-agent-state">
                <IconSparkles size={28} className="empty-sparkle-icon" />
                <h4>
                  {searchQuery ? "No Matching Messages" : "Research Assistant Ready"}
                </h4>
                <p>
                  {searchQuery
                    ? "Try a different search term."
                    : "Type a prompt below to start a research chat. You can ask follow-up questions to extend the conversation."}
                </p>
              </div>
            ) : (
              filteredMessages.map((msg) => {
                const isCollapsed = Boolean(collapsedIds[msg.id]);
                const isAssistant = msg.role === "assistant";
                return (
                  <div
                    key={msg.id}
                    className={`stream-message ${
                      msg.role === "user" ? "message-user" : "message-assistant"
                    }`}
                  >
                    <div
                      className="message-header"
                      style={isAssistant ? { cursor: "pointer" } : undefined}
                      onClick={isAssistant ? () => toggleAccordion(msg.id) : undefined}
                    >
                      {isAssistant && (
                        <span style={{ fontSize: "0.7rem", opacity: 0.75, marginRight: 2 }}>
                          {isCollapsed ? "▶" : "▼"}
                        </span>
                      )}
                      {msg.role === "user" ? (
                        <IconUser size={14} className="sender-avatar" />
                      ) : (
                        <IconSparkles size={14} className="sender-avatar" />
                      )}
                      <span className="sender-name">{msg.senderLabel}</span>
                      {isAssistant && (
                        <button
                          type="button"
                          className="action-icon-btn"
                          style={{ marginLeft: "auto", fontSize: "0.72rem", padding: "2px 6px" }}
                          onClick={(e) => {
                            e.stopPropagation();
                            void handleCopyMessage(msg.id, msg.content);
                          }}
                          title="Copy response"
                        >
                          {copiedMsgId === msg.id ? "Copied!" : "Copy"}
                        </button>
                      )}
                    </div>
                    {!isCollapsed && (
                      <div className="message-body">
                        <MessageBody message={msg} />
                      </div>
                    )}
                  </div>
                );
              })
            )}

            {isExecuting && (
              <div className="stream-message message-assistant">
                <div className="message-header">
                  <IconSparkles size={14} className="sender-avatar" />
                  <span className="sender-name">Research Assistant</span>
                </div>
                <div className="message-body">
                  <LoadingSpinner
                    size="small"
                    label={
                      activeWorkflow?.completed_tasks?.length
                        ? `Researching... (${activeWorkflow.completed_tasks.length} step(s) done)`
                        : "Researching... (local Ollama may take ~30-60s per step)"
                    }
                  />
                  <div className="assistant-card-actions" style={{ marginTop: 8 }}>
                    <button
                      type="button"
                      className="button-secondary-compact"
                      onClick={() => void pauseWorkflow()}
                    >
                      Pause
                    </button>
                    <button
                      type="button"
                      className="button-secondary-compact"
                      onClick={() => void cancelWorkflow()}
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              </div>
            )}

            {!isExecuting &&
              activeWorkflow &&
              activeWorkflow.status === "FAILED" && (
                <div className="stream-message message-assistant">
                  <div className="message-header">
                    <IconWarning size={14} className="sender-avatar" />
                    <span className="sender-name">Execution Stopped</span>
                  </div>
                  <div className="message-body chat-prewrap">
                    {activeWorkflow.observations?.length
                      ? activeWorkflow.observations
                          .map((o) =>
                            typeof o === "string"
                              ? o
                              : JSON.stringify(o, null, 2)
                          )
                          .join("\n")
                      : "The workflow failed before producing results."}
                  </div>
                </div>
              )}

            {!isExecuting &&
              activeWorkflow &&
              (activeWorkflow.status === "PAUSED" ||
                activeWorkflow.status === "WAITING_FOR_USER") && (
                <div className="stream-message message-assistant">
                  <div className="message-header">
                    <IconSparkles size={14} className="sender-avatar" />
                    <span className="sender-name">
                      {activeWorkflow.status === "WAITING_FOR_USER"
                        ? "Approval Required"
                        : "Paused"}
                    </span>
                  </div>
                  <div className="message-body">
                    {activeWorkflow.status === "WAITING_FOR_USER" && (
                      <div className="chat-prewrap" style={{ marginBottom: 8 }}>
                        {activeWorkflow.pending_approval?.command ? (
                          <>
                            <div>
                              <strong>Command:</strong>{" "}
                              <code>{activeWorkflow.pending_approval.command}</code>
                            </div>
                            {activeWorkflow.pending_approval.cwd && (
                              <div>
                                <strong>Directory:</strong>{" "}
                                <code>{activeWorkflow.pending_approval.cwd}</code>
                              </div>
                            )}
                            {activeWorkflow.pending_approval.reason && (
                              <div>
                                <strong>Reason:</strong>{" "}
                                {activeWorkflow.pending_approval.reason}
                              </div>
                            )}
                          </>
                        ) : (
                          activeWorkflow.awaiting_approval_reason ||
                          "The agent needs your permission to continue."
                        )}
                      </div>
                    )}
                    <div className="assistant-card-actions">
                      <button
                        type="button"
                        className="button-primary-compact"
                        onClick={() => void resumeWorkflow(true)}
                      >
                        {activeWorkflow.status === "WAITING_FOR_USER"
                          ? activeWorkflow.pending_approval?.command
                            ? "Approve & Run"
                            : "Approve & Continue"
                          : "Resume"}
                      </button>
                      <button
                        type="button"
                        className="button-secondary-compact"
                        onClick={() =>
                          activeWorkflow.status === "WAITING_FOR_USER"
                            ? void resumeWorkflow(false)
                            : void cancelWorkflow()
                        }
                      >
                        {activeWorkflow.status === "WAITING_FOR_USER"
                          ? "Deny"
                          : "Cancel"}
                      </button>
                    </div>
                  </div>
                </div>
              )}

            {!isExecuting && activeWorkflow && hasDraft && (
              <div className="stream-message message-assistant">
                <div className="message-body">
                  <div className="assistant-card-actions">
                    <button
                      type="button"
                      className="button-primary-compact"
                      onClick={() => void handleExport()}
                      disabled={isExporting}
                    >
                      {isExporting ? "Exporting..." : "Export .docx + .tex"}
                    </button>
                  </div>
                  {exportNote?.id === activeWorkflow.workflow_id && (
                    <div className="chat-prewrap" style={{ marginTop: 8 }}>
                      {exportNote.text}
                    </div>
                  )}
                </div>
              </div>
            )}

            {revising && (
              <div className="stream-message message-user">
                <div className="message-body chat-prewrap">{revising}</div>
                <LoadingSpinner size="small" label="Preparing the change..." />
              </div>
            )}

            {!revising && proposal && (
              <div className="stream-message message-assistant">
                <div className="message-header">
                  <IconSparkles size={14} className="sender-avatar" />
                  <span className="sender-name">Proposed change</span>
                </div>
                <div className="message-body chat-prewrap">
                  <div>
                    <strong>Request:</strong> {proposal.instruction}
                  </div>
                  {proposal.before && (
                    <div className="revision-block revision-removed">
                      <strong>{proposal.after ? "Before" : "Will be removed"}</strong>
                      <RichText text={proposal.before} />
                    </div>
                  )}
                  {proposal.after && (
                    <div className="revision-block revision-added">
                      <strong>{proposal.before ? "After" : "Will be added"}</strong>
                      <RichText text={proposal.after} />
                    </div>
                  )}
                  <div className="assistant-card-actions" style={{ marginTop: 8 }}>
                    <button
                      type="button"
                      className="button-primary-compact"
                      onClick={() => void resolveRevision(true)}
                    >
                      Accept
                    </button>
                    <button
                      type="button"
                      className="button-secondary-compact"
                      onClick={() => void resolveRevision(false)}
                    >
                      Discard
                    </button>
                  </div>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Bottom Chat Input */}
      <div className="agent-prompt-card agent-prompt-card-bottom">
        <textarea
          className="agent-prompt-textarea"
          placeholder={
            !selectedWorkspace
              ? "Select a workspace first..."
              : canRevise
                ? "Ask for a change to the draft (New Chat for a new task)..."
                : "Ask anything or describe your research task..."
          }
          value={promptText}
          onChange={(e) => setPromptText(e.target.value)}
          onKeyDown={handleKeyDown}
          rows={2}
          disabled={isBusy || !selectedWorkspace}
        />

        <div className="agent-prompt-card-footer">
          <span className="disclaimer-text">Enter to send · Shift+Enter for newline</span>
          <button
            className="agent-send-btn"
            onClick={handleSubmitGoal}
            disabled={isBusy || !promptText.trim() || !selectedWorkspace}
            title="Send (Enter)"
            type="button"
          >
            {isExecuting ? <LoadingSpinner size="small" label="" /> : <IconSend size={14} />}
          </button>
        </div>
      </div>
    </aside>
  );
};
