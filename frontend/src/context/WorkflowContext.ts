import { createContext } from "react";
import { CheckpointItem, WorkflowStateRead, WorkflowSummaryItem } from "../types/workflow";
import { AcademicWritingSection } from "../types/research";

export interface WorkflowContextType {
  activeWorkflow: WorkflowStateRead | null;
  workflowList: WorkflowSummaryItem[];
  isExecuting: boolean;
  /** what the running agent is doing, and the text it is writing */
  liveRun: { workflowId: string; label: string; text: string } | null;
  isLoadingWorkflow: boolean;
  workflowError: string | null;
  checkpoints: CheckpointItem[];
  editableWritingSections: AcademicWritingSection[];
  approvedItems: Record<string, boolean>;

  createWorkflow: (
    goal: string,
    success_criteria?: string[]
  ) => Promise<WorkflowStateRead>;
  executeWorkflow: (
    max_iterations?: number,
    workflowId?: string
  ) => Promise<WorkflowStateRead>;
  fetchWorkflows: () => Promise<void>;
  selectWorkflow: (workflowId: string) => Promise<void>;
  deleteWorkflow: (workflowId: string) => Promise<void>;
  pauseWorkflow: () => Promise<void>;
  resumeWorkflow: (approved?: boolean, userInput?: string) => Promise<void>;
  cancelWorkflow: () => Promise<void>;
  reviseDraft: (instruction: string) => Promise<boolean>;
  resolveRevision: (accept: boolean) => Promise<void>;
  fetchCheckpoints: () => Promise<void>;
  restoreCheckpoint: (iteration?: number) => Promise<WorkflowStateRead>;
  updateWritingSection: (id: string, content: string) => void;
  toggleItemApproval: (id: string) => void;
  clearWorkflowError: () => void;
  clearActiveWorkflow: () => void;
}

export const WorkflowContext = createContext<WorkflowContextType | undefined>(
  undefined
);
