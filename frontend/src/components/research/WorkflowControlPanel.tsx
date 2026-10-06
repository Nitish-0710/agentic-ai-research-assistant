import React, { useState } from "react";
import { useWorkflow } from "../../context/useWorkflow";
import { useWorkspace } from "../../context/useWorkspace";
import { LoadingSpinner } from "../LoadingSpinner";

export const WorkflowControlPanel: React.FC = () => {
  const { selectedWorkspace } = useWorkspace();
  const {
    activeWorkflow,
    isExecuting,
    workflowError,
    checkpoints,
    createWorkflow,
    executeWorkflow,
    restoreCheckpoint,
    clearWorkflowError,
    clearActiveWorkflow,
  } = useWorkflow();

  const [goalInput, setGoalInput] = useState("");
  const [criteriaInput, setCriteriaInput] = useState("");
  const [selectedCheckpointIter, setSelectedCheckpointIter] = useState<number | null>(null);

  const handleCreate = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    clearWorkflowError();
    const trimmedGoal = goalInput.trim();
    if (!trimmedGoal) return;

    const criteriaList = criteriaInput
      .split("\n")
      .map((c) => c.trim())
      .filter(Boolean);

    try {
      await createWorkflow(trimmedGoal, criteriaList);
    } catch {
      // Error handled in WorkflowProvider
    }
  };

  const handleExecute = async () => {
    try {
      await executeWorkflow();
    } catch {
      // Error handled in WorkflowProvider
    }
  };

  const handleRestore = async () => {
    if (selectedCheckpointIter === null) return;
    try {
      await restoreCheckpoint(selectedCheckpointIter);
    } catch {
      // Error handled in WorkflowProvider
    }
  };

  return (
    <div className="workflow-control-container">
      {workflowError && (
        <div className="error-banner" role="alert">
          <span className="error-icon">⚠️</span>
          <span className="error-message">{workflowError}</span>
        </div>
      )}

      {!activeWorkflow ? (
        <div className="create-workflow-card">
          <div className="card-header">
            <span className="header-icon">🚀</span>
            <div>
              <h3>Initiate Research Workflow</h3>
              <p>
                Define a high-level research goal for workspace{" "}
                <strong>"{selectedWorkspace?.name}"</strong> to launch the adaptive multi-agent orchestration runtime.
              </p>
            </div>
          </div>

          <form onSubmit={handleCreate} className="workflow-create-form">
            <div className="form-group">
              <label htmlFor="goal-input" className="form-label">
                Research Goal / Topic
              </label>
              <textarea
                id="goal-input"
                className="form-input form-textarea"
                placeholder="e.g. Conduct literature review and gap analysis on Federated Learning in Healthcare applications."
                value={goalInput}
                onChange={(e) => setGoalInput(e.target.value)}
                disabled={isExecuting}
                rows={3}
                required
              />
            </div>

            <div className="form-group">
              <label htmlFor="criteria-input" className="form-label">
                Success Criteria (One per line, optional)
              </label>
              <textarea
                id="criteria-input"
                className="form-input form-textarea"
                placeholder={"Find key literature papers\nIdentify 3 research gaps\nSynthesize review themes"}
                value={criteriaInput}
                onChange={(e) => setCriteriaInput(e.target.value)}
                disabled={isExecuting}
                rows={3}
              />
            </div>

            <button
              type="submit"
              className="button-primary"
              disabled={isExecuting || !goalInput.trim()}
            >
              {isExecuting ? (
                <LoadingSpinner size="small" label="Initializing Workflow..." />
              ) : (
                "Create Research Workflow"
              )}
            </button>
          </form>
        </div>
      ) : (
        <div className="active-workflow-dashboard">
          {/* Workflow Status Header */}
          <div className="dashboard-status-banner">
            <div className="status-banner-left">
              <span className="wf-id-tag">Workflow #{activeWorkflow.workflow_id.slice(0, 8)}</span>
              <h3 className="wf-goal-title">{activeWorkflow.goal}</h3>
              <span className={`status-pill status-${activeWorkflow.status.toLowerCase()}`}>
                Status: {activeWorkflow.status}
              </span>
            </div>

            <div className="status-banner-actions">
              <button
                className="button-secondary"
                onClick={clearActiveWorkflow}
                disabled={isExecuting}
                type="button"
              >
                + New Research Workflow
              </button>

              <button
                className="button-primary"
                onClick={handleExecute}
                disabled={isExecuting || activeWorkflow.status === "COMPLETED"}
                type="button"
              >
                {isExecuting ? (
                  <LoadingSpinner size="small" label="Agents Executing..." />
                ) : activeWorkflow.status === "COMPLETED" ? (
                  "✓ Goal Completed"
                ) : (
                  "▶ Execute / Continue Workflow"
                )}
              </button>
            </div>
          </div>

          {/* Progress & Plan Info */}
          <div className="dashboard-grid">
            <div className="dash-card">
              <h4>Execution Cycle & Plan</h4>
              <div className="metric-row">
                <span>Iteration Step:</span>
                <strong>{activeWorkflow.iteration}</strong>
              </div>
              <div className="metric-row">
                <span>Plan Version:</span>
                <strong>
                  {activeWorkflow.current_plan ? `v${activeWorkflow.current_plan.version}` : "v1"}
                </strong>
              </div>
              <div className="metric-row">
                <span>Completed Tasks:</span>
                <strong>{activeWorkflow.completed_tasks.length}</strong>
              </div>
              <div className="metric-row">
                <span>Pending Tasks:</span>
                <strong>{activeWorkflow.pending_tasks.length}</strong>
              </div>
            </div>

            {/* Checkpoint Timeline & Restoration */}
            <div className="dash-card">
              <h4>Checkpoint History ({checkpoints.length})</h4>
              {checkpoints.length === 0 ? (
                <p className="empty-subtext">No checkpoints saved yet.</p>
              ) : (
                <div className="checkpoint-selector-group">
                  <select
                    className="checkpoint-select"
                    value={selectedCheckpointIter !== null ? selectedCheckpointIter : ""}
                    onChange={(e) =>
                      setSelectedCheckpointIter(
                        e.target.value ? Number(e.target.value) : null
                      )
                    }
                  >
                    <option value="">Select iteration checkpoint...</option>
                    {checkpoints.map((cp) => (
                      <option key={cp.id} value={cp.iteration}>
                        Iteration #{cp.iteration} — Status: {cp.status}
                      </option>
                    ))}
                  </select>

                  <button
                    className="button-secondary"
                    onClick={handleRestore}
                    disabled={isExecuting || selectedCheckpointIter === null}
                    type="button"
                  >
                    Restore Checkpoint
                  </button>
                </div>
              )}
            </div>
          </div>

          {/* Tasks & Results Summary */}
          {activeWorkflow.completed_tasks.length > 0 && (
            <div className="dash-card full-width">
              <h4>Completed Agent Tasks</h4>
              <div className="tasks-list">
                {activeWorkflow.completed_tasks.map((task, idx) => (
                  <div key={idx} className="task-row">
                    <span className="task-status-icon">✓</span>
                    <div className="task-info">
                      <span className="task-obj">{task.objective}</span>
                      {task.assigned_agent_id && (
                        <span className="agent-badge">{task.assigned_agent_id}</span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
