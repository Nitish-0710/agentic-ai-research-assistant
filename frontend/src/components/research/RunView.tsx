import React, { useEffect, useState } from "react";
import { exportWorkflowApi, getSourcesApi, saveDraftFileApi, SourceEntry } from "../../api/workflows";
import { useAuth } from "../../auth/useAuth";
import { useWorkflow } from "../../context/useWorkflow";
import { useWorkspace } from "../../context/useWorkspace";
import { AgentResultItem, WorkflowStateRead } from "../../types/workflow";
import { AGENT_LABELS, formatAgentOutput, paperHeading } from "../../utils/agentOutput";
import { RichText } from "../workbench/RichText";

type Tab = "paper" | "agents" | "sources";

const label = (agentId?: string) => AGENT_LABELS[agentId ?? ""] || "Step";

interface Step {
  key: string;
  name: string;
  state: "done" | "failed" | "running" | "waiting";
  result?: AgentResultItem;
}

/** Finished work first, then what is running and what still waits. */
function buildSteps(workflow: WorkflowStateRead, running: boolean): Step[] {
  const steps: Step[] = (workflow.agent_results ?? []).map((r) => ({
    key: r.execution_id,
    name: r.result?.instruction ? "Requested change" : label(r.agent_id),
    state: r.error ? "failed" : "done",
    result: r,
  }));
  if (workflow.status === "COMPLETED") return steps;
  const current = workflow.current_task;
  const waiting = [...(current ? [current] : []), ...(workflow.pending_tasks ?? [])];
  waiting.forEach((task, i) =>
    steps.push({
      key: `next-${i}`,
      // an agent is only assigned when the step starts
      name: AGENT_LABELS[task.assigned_agent_id ?? ""] || task.objective.split(" for: ")[0],
      state: i === 0 && running ? "running" : "waiting",
    })
  );
  return steps;
}

const MARKS = { done: "✓", failed: "✕", running: "●", waiting: "○" };

function StepBody({ result }: { result: AgentResultItem }) {
  const papers = result.result?.papers;
  // a short list, with each abstract folded away
  if (!result.error && Array.isArray(papers) && papers.length > 0) {
    return (
      <ol className="paper-list">
        {(papers as Array<Record<string, unknown>>).map((p, i) => (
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
    );
  }
  const text = formatAgentOutput(result);
  // command output is shown exactly as the program printed it
  return typeof result.result?.command === "string" ? (
    <pre className="rich-code">{text}</pre>
  ) : (
    <RichText text={text} />
  );
}

export const RunView: React.FC<{ onShowFiles: () => void }> = ({ onShowFiles }) => {
  const { activeWorkflow, isExecuting, liveRun } = useWorkflow();
  const { fetchFileTree, openFile } = useWorkspace();
  const { token } = useAuth();
  const [tab, setTab] = useState<Tab>("paper");
  const [openStep, setOpenStep] = useState<string | null>(null);
  const [sources, setSources] = useState<{ id: string; items: SourceEntry[] } | null>(null);
  const [citedId, setCitedId] = useState<string | null>(null);
  const [note, setNote] = useState<{ id: string; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  const workflowId = activeWorkflow?.workflow_id;
  const resultCount = activeWorkflow?.agent_results?.length ?? 0;

  useEffect(() => {
    if (!token || !workflowId || !resultCount) return;
    let current = true;
    getSourcesApi(token, workflowId)
      .then((items) => current && setSources({ id: workflowId, items }))
      .catch(() => current && setSources({ id: workflowId, items: [] }));
    return () => {
      current = false;
    };
  }, [token, workflowId, resultCount]);

  if (!activeWorkflow) return null;

  const draft = [...(activeWorkflow.agent_results ?? [])]
    .reverse()
    .find((r) => r.agent_id === "writing_agent" && !r.error)?.result;
  const paper = draft ? String(draft.written_text || draft.body || "") : "";
  const title = typeof draft?.title === "string" ? draft.title : activeWorkflow.goal;
  const steps = buildSteps(activeWorkflow, isExecuting);
  const live = isExecuting && liveRun?.workflowId === workflowId ? liveRun : null;
  const items = sources && sources.id === workflowId ? sources.items : [];
  const cited = items.find((s) => s.id === citedId);
  const passages = (
    (draft?.verification as { support?: Array<{ id: string; passage: string; claim: string }> })
      ?.support ?? []
  ).filter((s) => s.id === citedId);
  // until there is a paper, the agents are the thing to watch
  const shown: Tab = tab === "paper" && !paper ? "agents" : tab;

  const act = async (work: () => Promise<string>, failure: string) => {
    setBusy(true);
    setNote(null);
    try {
      const text = await work();
      setNote({ id: activeWorkflow.workflow_id, text });
    } catch (err: unknown) {
      const reason = err instanceof Error ? err.message : failure;
      setNote({ id: activeWorkflow.workflow_id, text: `${failure} ${reason}` });
    } finally {
      setBusy(false);
    }
  };

  const handleExport = () =>
    act(async () => {
      const { files } = await exportWorkflowApi(token!, activeWorkflow.workflow_id);
      void fetchFileTree();
      return `Saved: ${files.join(", ")}`;
    }, "Could not export.");

  const handleOpenDraft = () =>
    act(async () => {
      const { draft_file } = await saveDraftFileApi(token!, activeWorkflow.workflow_id);
      if (!draft_file) return "There is no draft to open yet.";
      await fetchFileTree();
      await openFile(draft_file.path);
      onShowFiles();
      return `Opened: ${draft_file.path}`;
    }, "Could not open the draft.");

  const tabButton = (id: Tab, text: string) => (
    <button
      type="button"
      role="tab"
      aria-selected={shown === id}
      className={`run-tab ${shown === id ? "active" : ""}`}
      onClick={() => setTab(id)}
    >
      {text}
    </button>
  );

  return (
    <div className="run-view">
      <div className="run-toolbar">
        <div className="run-tabs" role="tablist">
          {tabButton("paper", "Paper")}
          {tabButton("agents", `Agents ${steps.filter((s) => s.state === "done").length}/${steps.length}`)}
          {tabButton("sources", `Sources ${items.length}`)}
        </div>
        {draft && !isExecuting && (
          <div className="run-actions">
            <button type="button" className="button-secondary-compact" onClick={() => void handleOpenDraft()} disabled={busy}>
              Open in editor
            </button>
            <button type="button" className="button-primary-compact" onClick={() => void handleExport()} disabled={busy}>
              {busy ? "Working..." : "Export .docx + .tex"}
            </button>
          </div>
        )}
      </div>
      {note && note.id === workflowId && <div className="run-note">{note.text}</div>}

      <div className="run-content">
        <div className="run-scroll">
          {live?.text && (
            <div className="run-page run-live">
              <strong>{live.label}</strong>
              <div className="chat-prewrap">{live.text}</div>
            </div>
          )}

          {shown === "paper" && (
            <article className="run-page run-paper">
              <h1>{title}</h1>
              <RichText text={paper} onCite={setCitedId} />
            </article>
          )}

          {shown === "agents" && (
            <ol className="run-page step-list">
              {steps.length === 0 && <li className="step-empty">The agents have not started yet.</li>}
              {steps.map((step) => (
                <li key={step.key} className={`step step-${step.state}`}>
                  <button
                    type="button"
                    className="step-head"
                    aria-expanded={openStep === step.key}
                    disabled={!step.result}
                    onClick={() => setOpenStep(openStep === step.key ? null : step.key)}
                  >
                    <span className="step-mark">{MARKS[step.state]}</span>
                    <span className="step-name">{step.name}</span>
                    <span className="step-state">
                      {step.state === "waiting" &&
                      (activeWorkflow.status === "CANCELLED" || activeWorkflow.status === "FAILED")
                        ? "not run"
                        : step.state}
                    </span>
                  </button>
                  {openStep === step.key && step.result && (
                    <div className="step-body">
                      <StepBody result={step.result} />
                    </div>
                  )}
                </li>
              ))}
            </ol>
          )}

          {shown === "sources" && (
            <div className="run-page">
              {items.length === 0 && <p>No sources have been recorded yet.</p>}
              {items.map((source) => (
                <button key={source.id} type="button" className="source-row" onClick={() => setCitedId(source.id)}>
                  <span className="cite-link">[{source.id}]</span> {source.label}
                </button>
              ))}
            </div>
          )}
        </div>

        {citedId && (
          <aside className="source-drawer" aria-label="Source">
            <div className="source-drawer-head">
              <strong>[{citedId}]</strong>
              <button type="button" className="button-secondary-compact" onClick={() => setCitedId(null)}>
                Close
              </button>
            </div>
            {cited ? (
              <>
                <p className="source-label">{cited.label}</p>
                {cited.url && (
                  <a href={cited.url} target="_blank" rel="noreferrer">
                    Open the paper
                  </a>
                )}
                {passages.map((p, i) => (
                  <div key={i} className="source-support">
                    <div className="source-caption">Sentence in your draft</div>
                    <p>{p.claim}</p>
                    <div className="source-caption">Matching passage</div>
                    <blockquote className="rich-quote">{p.passage}</blockquote>
                  </div>
                ))}
                <div className="source-caption">Recorded text</div>
                <pre className="rich-code source-text">{cited.text}</pre>
              </>
            ) : (
              <p>This marker matches no recorded source.</p>
            )}
          </aside>
        )}
      </div>
    </div>
  );
};
