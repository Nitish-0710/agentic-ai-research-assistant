import React, { useEffect, useMemo, useRef, useState } from "react";
import { useWorkflow } from "../../context/useWorkflow";
import { useWorkspace } from "../../context/useWorkspace";
import { AgentResultItem } from "../../types/workflow";
import { LoadingSpinner } from "../LoadingSpinner";
import {
  IconChevronRight,
  IconClose,
  IconFolder,
  IconPlus,
  IconSend,
  IconSparkles,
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

const AGENT_LABELS: Record<string, string> = {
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

function formatAgentOutput(item: AgentResultItem): string {
  const res = item.result || {};

  if (item.agent_id === "literature_search_agent" && Array.isArray(res.papers)) {
    const papers = res.papers as Array<Record<string, unknown>>;
    if (papers.length === 0) {
      return "No papers were found for this query.";
    }
    return papers
      .map((p, idx) => {
        const title = typeof p.title === "string" ? p.title : "Untitled Paper";
        const year = p.year ? ` (${p.year})` : "";
        const authors = Array.isArray(p.authors)
          ? p.authors.slice(0, 3).join(", ")
          : "";
        const abstract =
          typeof p.abstract === "string" ? `\n   ${p.abstract}` : "";
        return `${idx + 1}. ${title}${year}${authors ? ` — ${authors}` : ""}${abstract}`;
      })
      .join("\n\n");
  }

  const textCandidates = [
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

  if (Array.isArray(res.reference_entries) && res.reference_entries.length > 0) {
    return res.reference_entries.join("\n");
  }

  if (item.error) {
    return `Error: ${item.error}`;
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
    ...results.map((r) => ({
      id: `${workflowId}-${r.execution_id}`,
      role: "assistant" as const,
      senderLabel: AGENT_LABELS[r.agent_id] || "Research Assistant",
      content: formatAgentOutput(r),
    })),
  ];
}

export const AgentPanel: React.FC<AgentPanelProps> = ({ isOpen, onToggle }) => {
  const {
    activeWorkflow,
    isExecuting,
    workflowError,
    createWorkflow,
    executeWorkflow,
    clearWorkflowError,
    clearActiveWorkflow,
  } = useWorkflow();

  const { selectedWorkspace } = useWorkspace();

  const [promptText, setPromptText] = useState("");
  const [pastMessages, setPastMessages] = useState<ChatMessage[]>([]);
  const [pendingPrompt, setPendingPrompt] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);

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

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [chatHistory.length, isExecuting]);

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
    clearWorkflowError();
  };

  const handleSubmitGoal = async () => {
    const goal = promptText.trim();
    if (!goal || isExecuting || !selectedWorkspace) return;

    clearWorkflowError();
    setPromptText("");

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
            <span className="panel-subtitle">Research Chat</span>
          </div>
        </div>

        <div className="header-actions">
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

      {/* Chat History */}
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

        <div className="agent-trajectory-stream">
          {chatHistory.length === 0 && !isExecuting ? (
            <div className="empty-agent-state">
              <IconSparkles size={28} className="empty-sparkle-icon" />
              <h4>Research Assistant Ready</h4>
              <p>
                Type a prompt below to start a research chat. You can ask follow-up questions to extend the conversation.
              </p>
            </div>
          ) : (
            chatHistory.map((msg) => (
              <div
                key={msg.id}
                className={`stream-message ${
                  msg.role === "user" ? "message-user" : "message-assistant"
                }`}
              >
                <div className="message-header">
                  {msg.role === "user" ? (
                    <IconUser size={14} className="sender-avatar" />
                  ) : (
                    <IconSparkles size={14} className="sender-avatar" />
                  )}
                  <span className="sender-name">{msg.senderLabel}</span>
                </div>
                <div className="message-body chat-prewrap">{msg.content}</div>
              </div>
            ))
          )}

          {isExecuting && (
            <div className="stream-message message-assistant">
              <div className="message-header">
                <IconSparkles size={14} className="sender-avatar" />
                <span className="sender-name">Research Assistant</span>
              </div>
              <div className="message-body">
                <LoadingSpinner size="small" label="Researching..." />
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* Bottom Chat Input */}
      <div className="agent-prompt-card agent-prompt-card-bottom">
        <textarea
          className="agent-prompt-textarea"
          placeholder={
            selectedWorkspace
              ? "Ask anything or describe your research task..."
              : "Select a workspace first..."
          }
          value={promptText}
          onChange={(e) => setPromptText(e.target.value)}
          onKeyDown={handleKeyDown}
          rows={2}
          disabled={isExecuting || !selectedWorkspace}
        />

        <div className="agent-prompt-card-footer">
          <span className="disclaimer-text">Enter to send · Shift+Enter for newline</span>
          <button
            className="agent-send-btn"
            onClick={handleSubmitGoal}
            disabled={isExecuting || !promptText.trim() || !selectedWorkspace}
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
