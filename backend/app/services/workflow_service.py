from __future__ import annotations

from uuid import UUID, uuid4
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.ai.workflows.checkpoints import WorkflowCheckpointer, WorkflowCheckpoint
from app.ai.workflows.execution import WorkflowExecutionEngine
from app.ai.workflows.graph import create_workflow_graph
from app.ai.workflows.persistence import WorkflowPersistenceService
from app.ai.workflows.state import (
    WorkflowState,
    create_initial_workflow_state,
)
from app.api.dependencies.auth import verify_workspace_ownership
from app.models.user import UserModel
from app.platform.workspace.validation import WorkspaceNotFoundError
from app.repositories.workflow_repository import WorkflowRepository, to_uuid
from app.services.workspace_service import WorkspaceService


class WorkflowService:
    """Application service for research workflow orchestration boundary per Phase 11.3.

    Coordinates API requests with existing WorkflowExecutionEngine, WorkflowPersistenceService,
    WorkflowRepository, and WorkspaceService boundaries without duplicating orchestration logic.
    """

    def __init__(
        self,
        session: Session,
        workspace_service: WorkspaceService,
    ) -> None:
        self.session = session
        self.repository = WorkflowRepository(session=session)
        self.workspace_service = workspace_service
        self.persistence_service = WorkflowPersistenceService(session=session)

    def _verify_workspace_access(
        self, workspace_id: UUID | str, current_user: UserModel
    ) -> Any:
        """Verify that the referenced workspace exists and belongs to the authenticated user.

        Raises HTTP 404 if workspace does not exist, or HTTP 403 if user lacks access.
        """
        try:
            ws_uuid = to_uuid(workspace_id)
            workspace = self.workspace_service.get_workspace(ws_uuid)
            verify_workspace_ownership(workspace, current_user)
            return workspace
        except WorkspaceNotFoundError:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Workspace '{workspace_id}' not found",
            )
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Workspace '{workspace_id}' access invalid: {str(exc)}",
            )

    def create_workflow(
        self,
        current_user: UserModel,
        workspace_id: UUID,
        goal: str,
        success_criteria: list[str] | None = None,
    ) -> WorkflowState:
        """Create a new research workflow state and persist initial record per Phase 11.3 §3."""
        # 1. Validate workspace existence and ownership
        self._verify_workspace_access(workspace_id, current_user)

        # 2. Generate new workflow ID
        workflow_id = str(uuid4())

        # 3. Construct canonical WorkflowState using existing create_initial_workflow_state
        initial_state = create_initial_workflow_state(
            workflow_id=workflow_id,
            goal=goal,
            success_criteria=success_criteria or [],
            workspace_id=str(workspace_id),
        )

        # 4. Persist initial state via existing WorkflowPersistenceService
        self.persistence_service.persist_checkpoint(
            workflow_id=workflow_id,
            state=initial_state,
        )

        return initial_state

    def get_workflow(
        self,
        current_user: UserModel,
        workflow_id: UUID | str,
    ) -> WorkflowState:
        """Retrieve persisted workflow state after verifying user ownership of associated workspace per Phase 11.3 §5."""
        wf_uuid = to_uuid(workflow_id)
        wf_model = self.repository.get_workflow(wf_uuid)
        if wf_model is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Workflow '{workflow_id}' not found",
            )

        # Verify ownership of workspace owning this workflow
        self._verify_workspace_access(wf_model.workspace_id, current_user)

        # Restore full state from latest checkpoint or database snapshot
        restored_state = self.persistence_service.restore_workflow_state(str(wf_uuid))
        if restored_state is not None:
            return restored_state

        # Fallback state if no checkpoint snapshot exists yet
        return WorkflowState(
            workflow_id=str(wf_model.id),
            workspace_id=str(wf_model.workspace_id),
            goal=wf_model.goal,
            success_criteria=[],
            current_plan=None,
            pending_tasks=[],
            completed_tasks=[],
            current_task=None,
            agent_results=[],
            observations=[],
            evaluations=[],
            context=None,
            iteration=wf_model.iteration,
            status=wf_model.status,
        )

    def execute_workflow(
        self,
        current_user: UserModel,
        workflow_id: UUID | str,
        max_iterations: int | None = None,
    ) -> WorkflowState:
        """Execute workflow using EXISTING WorkflowExecutionEngine & LangGraph runtime per Phase 11.3 §4."""
        # 1. Verify ownership and load current state
        current_state = self.get_workflow(current_user, workflow_id)

        # 2. Configure checkpointer using existing persistence service
        checkpointer = WorkflowCheckpointer(
            persistence_service=self.persistence_service,
            session=self.session,
        )

        # 3. Instantiate WorkflowExecutionEngine with existing runtime engine
        iterations_limit = max_iterations if max_iterations is not None else 10
        engine = WorkflowExecutionEngine(
            checkpointer=checkpointer,
            max_iterations=iterations_limit,
            persistence_service=self.persistence_service,
            session=self.session,
        )

        # 4. Compose runtime dependencies and run execution engine through existing LangGraph workflow
        from app.ai.orchestrator.registry import get_default_agent_registry

        agent_registry = get_default_agent_registry()
        context_manager = getattr(self.workspace_service, "context_manager", None)
        resulting_state = engine.run(
            current_state,
            graph=create_workflow_graph(
                agent_registry=agent_registry,
                context_manager=context_manager,
            ),
        )

        # 5. Persist final resulting state
        self.persistence_service.persist_workflow_state(resulting_state)

        # 6. Record workflow outcome in ProjectMemory when MemoryService is wired
        if context_manager is not None and context_manager.memory_service is not None:
            try:
                ws_id = str(resulting_state.get("workspace_id", ""))
                goal = str(resulting_state.get("goal", ""))
                completed_count = len(resulting_state.get("completed_tasks", []))
                if ws_id and goal:
                    context_manager.memory_service.store_project_memory(
                        workspace_id=ws_id,
                        key=f"workflow:{resulting_state.get('workflow_id', workflow_id)}",
                        content=(
                            f"Goal: {goal} | Status: {resulting_state.get('status')} | "
                            f"Completed tasks: {completed_count}"
                        ),
                        category="WORKFLOW_SUMMARY",
                    )
                    context_manager.cache.invalidate_workspace(ws_id)
            except Exception:
                # Memory recording is best-effort and should not fail workflow execution
                pass

        return resulting_state

    def get_checkpoint(
        self,
        current_user: UserModel,
        workflow_id: UUID | str,
        iteration: int | None = None,
    ) -> WorkflowCheckpoint:
        """Retrieve a specific or latest checkpoint snapshot per Phase 11.3 §6."""
        # Verify workflow authorization first
        self.get_workflow(current_user, workflow_id)

        cp = self.persistence_service.get_checkpoint(str(workflow_id), iteration)
        if cp is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No checkpoint found for workflow '{workflow_id}'"
                + (f" at iteration {iteration}" if iteration is not None else ""),
            )
        return cp

    def list_checkpoints(
        self,
        current_user: UserModel,
        workflow_id: UUID | str,
    ) -> list[WorkflowCheckpoint]:
        """List all checkpoint records for a workflow in chronological order per Phase 11.3 §6."""
        # Verify workflow authorization first
        self.get_workflow(current_user, workflow_id)

        return self.persistence_service.list_checkpoints(str(workflow_id))

    def restore_from_checkpoint(
        self,
        current_user: UserModel,
        workflow_id: UUID | str,
        iteration: int | None = None,
    ) -> WorkflowState:
        """Restore workflow state from existing checkpoint using existing runtime per Phase 11.3 §6."""
        # Verify workflow authorization first
        self.get_workflow(current_user, workflow_id)

        checkpointer = WorkflowCheckpointer(
            persistence_service=self.persistence_service,
            session=self.session,
        )
        engine = WorkflowExecutionEngine(
            checkpointer=checkpointer,
            persistence_service=self.persistence_service,
            session=self.session,
        )

        restored_state = engine.restore_from_checkpoint(str(workflow_id), iteration)
        if restored_state is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Unable to restore state for workflow '{workflow_id}' from checkpoint",
            )

        # Synchronize restored state into database tables
        self.persistence_service.persist_workflow_state(restored_state)

        return restored_state
