export interface TaskItem {
  task_id?: string;
  id?: string;
  task_ref?: string;
  objective: string;
  status: string;
  priority?: number;
  required_capabilities?: string[];
  dependencies?: string[];
  assigned_agent_id?: string;
  input?: Record<string, unknown>;
}

export interface AgentResultItem {
  execution_id: string;
  agent_id: string;
  status: string;
  result?: Record<string, unknown>;
  evidence?: unknown[];
  sources?: unknown[];
  confidence?: number;
  error?: string;
  task_id?: string;
}

export interface EvaluationRecord {
  goal_completed: boolean;
  requires_replanning: boolean;
  completed_criteria?: string[];
  unmet_criteria?: string[];
  observations?: unknown[];
  recommendations?: string[];
  progress_score?: number;
  verdict?: string;
  iteration?: number;
}

export interface PlanItem {
  version: number;
  plan_id?: string;
  objective?: string;
  success_criteria?: string[];
  status?: string;
  tasks?: TaskItem[];
}

export interface WorkflowStateRead {
  workflow_id: string;
  workspace_id: string;
  goal: string;
  success_criteria: string[];
  status: string;
  iteration: number;
  current_plan?: PlanItem | null;
  pending_tasks: TaskItem[];
  completed_tasks: TaskItem[];
  current_task?: TaskItem | null;
  agent_results: AgentResultItem[];
  observations: Record<string, unknown>[];
  evaluations: EvaluationRecord[];
  context?: Record<string, unknown> | null;
  awaiting_approval_reason?: string | null;
  pending_revision?: PendingRevision | null;
  draft_file?: { path: string } | null;
  pending_approval?: {
    type?: string;
    command?: string;
    cwd?: string;
    reason?: string;
    task_id?: string;
    outline?: string;
  } | null;
}

export interface CheckpointItem {
  id: string;
  workflow_id: string;
  iteration: number;
  status: string;
  created_at?: string;
  state_snapshot?: Record<string, unknown>;
}

export interface CheckpointListResponse {
  items: CheckpointItem[];
}

export interface WorkflowSummaryItem {
  workflow_id: string;
  workspace_id: string;
  goal: string;
  status: string;
  iteration: number;
  created_at?: string;
}

export interface WorkflowListResponse {
  items: WorkflowSummaryItem[];
}

/** A change to the draft that waits for the user to accept or discard it. */
export interface PendingRevision {
  instruction: string;
  before: string;
  after: string;
  /** the whole draft as it would be after accepting */
  result?: { body?: string };
}
