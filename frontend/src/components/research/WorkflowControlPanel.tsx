import React, { useState } from "react";
import { useWorkflow } from "../../context/useWorkflow";
import { useWorkspace } from "../../context/useWorkspace";
import { AgentResultItem } from "../../types/workflow";
import { LoadingSpinner } from "../LoadingSpinner";
import { IconPlus, IconSend, IconSparkles, IconUser } from "../icons/SvgIcons";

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

export const WorkflowControlPanel: React.FC = () => {
  const { selectedWorkspace } = useWorkspace();
  const {
    activeWorkflow,
    isExecuting,
    workflowError,
    createWorkflow,
    executeWorkflow,
    clearWorkflowError,
    clearActiveWorkflow,
  } = useWorkflow();

  const [promptInput, setPromptInput] = useState("");

  const handleSend = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    clearWorkflowError();
    const goal = promptInput.trim();
    if (!goal || isExecuting || !selectedWorkspace) return;

    setPromptInput("");
    try {
      const created = await createWorkflow(goal);
      if (created?.workflow_id) {
        await executeWorkflow(undefined, created.workflow_id);
      }
    } catch {
      // Error surfaced via workflowError
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      void handleSend();
    }
  };

  const handleContinue = async () => {
    clearWorkflowError();
    try {
      await executeWorkflow();
    } catch {
      // Error surfaced via workflowError
    }
  };

  const results = activeWorkflow?.agent_results || [];

  return (
    <div className="agent-chat-view">
      <div className="agent-chat-header">
        <div className="agent-chat-title">
          <IconSparkles size={18} className="runtime-icon" />
          <span>Research Assistant</span>
        </div>
        {activeWorkflow && !isExecuting && (
          <button
            type="button"
            className="button-secondary-compact"
            onClick={clearActiveWorkflow}
          >
            <IconPlus size={14} /> New Chat
          </button>
        )}
      </div>

      {workflowError && (
        <div className="error-banner" role="alert">
          <span className="error-icon">⚠️</span>
          <span className="error-message">{workflowError}</span>
        </div>
      )}

      <div className="agent-chat-messages">
        {!activeWorkflow ? (
          <div className="agent-chat-empty">
            <IconSparkles size={32} className="empty-sparkle-icon" />
            <h3>How can I help with your research?</h3>
            <p>
              Ask a research question, request a literature review, or describe a paper you want to draft
              {selectedWorkspace ? ` in "${selectedWorkspace.name}"` : ""}.
            </p>
          </div>
        ) : (
          <>
            <div className="chat-bubble chat-bubble-user">
              <div className="chat-bubble-sender">
                <IconUser size={14} />
                <span>You</span>
              </div>
              <div className="chat-bubble-body">{activeWorkflow.goal}</div>
            </div>

            {results.map((item) => (
              <div key={item.execution_id} className="chat-bubble chat-bubble-assistant">
                <div className="chat-bubble-sender">
                  <IconSparkles size={14} />
                  <span>{AGENT_LABELS[item.agent_id] || "Research Assistant"}</span>
                </div>
                <div className="chat-bubble-body chat-prewrap">
                  {formatAgentOutput(item)}
                </div>
              </div>
            ))}

            {isExecuting && (
              <div className="chat-bubble chat-bubble-assistant">
                <div className="chat-bubble-sender">
                  <IconSparkles size={14} />
                  <span>Research Assistant</span>
                </div>
                <div className="chat-bubble-body">
                  <LoadingSpinner size="small" label="Researching and generating response..." />
                </div>
              </div>
            )}

            {!isExecuting && activeWorkflow.status !== "COMPLETED" && (
              <div className="chat-continue-row">
                <button
                  type="button"
                  className="button-primary"
                  onClick={handleContinue}
                >
                  Run Research
                </button>
              </div>
            )}
          </>
        )}
      </div>

      <form className="agent-chat-input-bar" onSubmit={handleSend}>
        <textarea
          className="agent-chat-textarea"
          placeholder={
            selectedWorkspace
              ? "Ask anything or describe your research goal..."
              : "Select a workspace first to start chatting..."
          }
          value={promptInput}
          onChange={(e) => setPromptInput(e.target.value)}
          onKeyDown={handleKeyDown}
          rows={2}
          disabled={isExecuting || !selectedWorkspace}
        />
        <button
          type="submit"
          className="agent-chat-send-btn"
          disabled={isExecuting || !promptInput.trim() || !selectedWorkspace}
          title="Send (Enter)"
          aria-label="Send"
        >
          {isExecuting ? <LoadingSpinner size="small" label="" /> : <IconSend size={16} />}
        </button>
      </form>
    </div>
  );
};
