import { createContext } from "react";
import { CheckpointItem, WorkflowStateRead } from "../types/workflow";
import { AcademicWritingSection } from "../types/research";

export interface WorkflowContextType {
  activeWorkflow: WorkflowStateRead | null;
  isExecuting: boolean;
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
