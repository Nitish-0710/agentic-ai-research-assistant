import React, { useEffect, useMemo, useRef, useState } from "react";
import { useAuth } from "../../auth/useAuth";
import { useWorkflow } from "../../context/useWorkflow";
import { useWorkspace } from "../../context/useWorkspace";
import { AgentResultItem } from "../../types/workflow";
import { LoadingSpinner } from "../LoadingSpinner";
import { RichText } from "./RichText";
import { PROMPT_EVENT, PromptRequest } from "../../utils/promptBus";
import { OutlineApproval } from "./OutlineApproval";
import { DraftCompare } from "./DraftCompare";
import { askWorkspaceApi } from "../../api/ask";
import { ModelSettingsDialog } from "./ModelSettingsDialog";
import {
  IconChevronRight,
  IconClose,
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
}

function workflowToMessages(
  workflowId: string,
  goal: string,
  results: AgentResultItem[]
): ChatMessage[] {
  const request = (id: string, content: string): ChatMessage => ({
    id,
    role: "user",
    senderLabel: "You",
    content,
  });
  const messages = [request(`${workflowId}-user`, goal)];
  if (results.length) {
    const failed = results.filter((r) => r.error).length;
    messages.push({
      id: `${workflowId}-summary`,
      role: "assistant",
      senderLabel: "Research Assistant",
      content:
        `${results.length - failed} steps finished` +
        (failed ? `, ${failed} failed` : "") +
        ". Read the paper, each agent's work and the sources in the centre.",
    });
  }
  // each requested change to the draft stays visible
  for (const r of results) {
    const asked = r.result?.instruction;
    if (typeof asked === "string") {
      messages.push(request(`${workflowId}-${r.execution_id}`, asked));
    }
  }
  return messages;
}

const statusText = (status: string) =>
  status.charAt(0) + status.slice(1).toLowerCase().replace(/_/g, " ");

const MessageBody: React.FC<{ message: ChatMessage }> = ({ message }) =>
  message.role === "user" ? (
    <div className="chat-prewrap">{message.content}</div>
  ) : (
    <RichText text={message.content} />
  );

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
    liveRun,
    reviseDraft,
    resolveRevision,
    fetchWorkflows,
    selectWorkflow,
    deleteWorkflow,
    clearWorkflowError,
    clearActiveWorkflow,
  } = useWorkflow();

  const { selectedWorkspace, openFile } = useWorkspace();
  const { token } = useAuth();

  const [isComparing, setIsComparing] = useState(false);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  // a question answered from the files, without starting a research run
  const [isQuick, setIsQuick] = useState(false);
  const [isAsking, setIsAsking] = useState(false);
  const [quickMessages, setQuickMessages] = useState<ChatMessage[]>([]);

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
  const isBusy = isExecuting || revising !== null || isAsking;

  const latestBody = [...(activeWorkflow?.agent_results ?? [])]
    .reverse()
    .find((r) => r.agent_id === "writing_agent" && !r.error)?.result?.body;

  const handleRevision = async (accept: boolean) => {
    setIsComparing(false);
    await resolveRevision(accept);
    // show the accepted text if the draft is already open as a file
    const path = activeWorkflow?.draft_file?.path;
    if (accept && path) await openFile(path).catch(() => undefined);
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

  useEffect(() => {
    const fill = (event: Event) => {
      const { text, quick } = (event as CustomEvent<PromptRequest>).detail;
      setPromptText(text);
      setIsQuick(quick);
    };
    window.addEventListener(PROMPT_EVENT, fill);
    return () => window.removeEventListener(PROMPT_EVENT, fill);
  }, []);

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
        ).filter((m) => !isExecuting || !m.id.endsWith("-summary"))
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

    return [...combined, ...quickMessages];
  }, [pastMessages, activeWorkflow, pendingPrompt, quickMessages, isExecuting]);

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
    setQuickMessages([]);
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
    setQuickMessages([]);
    setPendingPrompt(null);
    setIsHistoryOpen(false);
    await selectWorkflow(workflowId);
  };

  const handleQuickQuestion = async (question: string) => {
    if (!token || !selectedWorkspace) return;
    const id = `quick-${Date.now()}`;
    const say = (message: ChatMessage) => setQuickMessages((prev) => [...prev, message]);
    say({ id: `${id}-q`, role: "user", senderLabel: "You", content: question });
    setIsAsking(true);
    let content: string;
    try {
      const found = await askWorkspaceApi(token, selectedWorkspace.id, question);
      content = [found.answer, ...(found.sources.length ? ["", ...found.sources] : [])].join("\n");
    } catch (err: unknown) {
      content = err instanceof Error ? err.message : "The question could not be answered.";
    }
    say({ id: `${id}-a`, role: "assistant", senderLabel: "Quick answer", content });
    setIsAsking(false);
  };

  const handleSubmitGoal = async () => {
    const goal = promptText.trim();
    if (!goal || isBusy || !selectedWorkspace) return;

    clearWorkflowError();
    setPromptText("");
    setIsHistoryOpen(false);

    if (isQuick) {
      await handleQuickQuestion(goal);
      return;
    }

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

    // earlier quick answers stay above the new request
    setPastMessages((prev) => [...prev, ...quickMessages]);
    setQuickMessages([]);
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
            className="action-icon-btn"
            onClick={() => setIsSettingsOpen((prev) => !prev)}
            title="Model and account settings"
            type="button"
            aria-label="Model and account settings"
          >
            ⚙
          </button>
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
                        {statusText(wf.status)}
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
                      (liveRun?.workflowId === activeWorkflow?.workflow_id && liveRun?.label
                        ? liveRun.label
                        : "Working") +
                      (activeWorkflow?.completed_tasks?.length
                        ? ` (${activeWorkflow.completed_tasks.length} of ${
                            activeWorkflow.completed_tasks.length +
                            activeWorkflow.pending_tasks.length +
                            (activeWorkflow.current_task ? 1 : 0)
                          } steps done)`
                        : " (a full paper takes about 6 minutes on local models)")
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
                    {activeWorkflow.pending_approval?.type === "outline" &&
                    activeWorkflow.status === "WAITING_FOR_USER" ? (
                      <OutlineApproval
                        key={activeWorkflow.workflow_id}
                        outline={activeWorkflow.pending_approval.outline ?? ""}
                        onApprove={(outline) => void resumeWorkflow(true, outline)}
                        onCancel={() => void resumeWorkflow(false)}
                      />
                    ) : (
                      <>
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
                            <div>
                              This runs on your computer with your own permissions.
                            </div>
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
                      </>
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
                      onClick={() => void handleRevision(true)}
                    >
                      Accept
                    </button>
                    {typeof latestBody === "string" && proposal.result?.body && (
                      <button
                        type="button"
                        className="button-secondary-compact"
                        onClick={() => setIsComparing(true)}
                      >
                        Compare side by side
                      </button>
                    )}
                    <button
                      type="button"
                      className="button-secondary-compact"
                      onClick={() => void handleRevision(false)}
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
              : isQuick
                ? "Ask about the files in this project..."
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
          <label className="disclaimer-text" title="Answer from your files, without a research run">
            <input
              type="checkbox"
              checked={isQuick}
              onChange={(e) => setIsQuick(e.target.checked)}
            />{" "}
            Quick question{isAsking ? " · reading files..." : ""}
          </label>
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
    {isSettingsOpen && <ModelSettingsDialog onClose={() => setIsSettingsOpen(false)} />}
      {isComparing && proposal?.result?.body && typeof latestBody === "string" && (
        <DraftCompare
          before={latestBody}
          after={proposal.result.body}
          onAccept={() => void handleRevision(true)}
          onDiscard={() => void handleRevision(false)}
          onClose={() => setIsComparing(false)}
        />
      )}
    </aside>
  );
};
