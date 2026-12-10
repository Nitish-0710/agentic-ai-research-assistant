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
    WorkflowStatus,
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

    def list_workflows(
        self,
        current_user: UserModel,
        workspace_id: UUID | str,
    ) -> list[dict[str, Any]]:
        """List all workflows/chats for an authorized workspace."""
        self._verify_workspace_access(workspace_id, current_user)
        models = self.repository.list_workflows(workspace_id)
        return [
            {
                "workflow_id": str(m.id),
                "workspace_id": str(m.workspace_id),
                "goal": m.goal,
                "status": m.status,
                "iteration": m.iteration,
                "created_at": m.created_at,
            }
            for m in models
        ]

    def delete_workflow(
        self,
        current_user: UserModel,
        workflow_id: UUID | str,
    ) -> None:
        """Delete a workflow/chat after verifying workspace ownership."""
        wf_uuid = to_uuid(workflow_id)
        wf_model = self.repository.get_workflow(wf_uuid)
        if wf_model is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Workflow '{workflow_id}' not found",
            )
        self._verify_workspace_access(wf_model.workspace_id, current_user)
        self.repository.delete_workflow(wf_uuid)

    def _run_engine_for_state(
        self,
        current_state: WorkflowState,
        max_iterations: int | None = None,
        control: Any | None = None,
    ) -> WorkflowState:
        from app.ai.orchestrator.registry import get_default_agent_registry
        from app.ai.workflows.runtime_manager import get_workflow_runtime_manager

        wf_id = str(current_state["workflow_id"])
        runtime_mgr = get_workflow_runtime_manager()
        checkpointer = WorkflowCheckpointer(
            persistence_service=self.persistence_service,
            session=self.session,
        )
        iterations_limit = max_iterations if max_iterations is not None else 10
        engine = WorkflowExecutionEngine(
            checkpointer=checkpointer,
            max_iterations=iterations_limit,
            persistence_service=self.persistence_service,
            session=self.session,
        )

        agent_registry = get_default_agent_registry()
        context_manager = getattr(self.workspace_service, "context_manager", None)

        # Ensure workspace_root is populated in context metadata for codebase tools
        ws_id_val = current_state.get("workspace_id")
        if ws_id_val:
            from app.platform.context_manager.contracts import ContextPackage

            ctx_obj = current_state.get("context")
            if not isinstance(ctx_obj, ContextPackage):
                ctx_obj = ContextPackage()
                current_state["context"] = ctx_obj
            if not ctx_obj.metadata.get("workspace_root"):
                try:
                    ws_model = self.workspace_service.repository.get_by_id(to_uuid(ws_id_val))
                    if ws_model is not None and getattr(ws_model, "root_path", None):
                        ctx_obj.metadata["workspace_root"] = str(ws_model.root_path)
                except Exception as exc:
                    logger.warning("Failed to resolve workspace_root for %s: %s", ws_id_val, exc)
        coordinator_llm = None
        lit_agent = agent_registry.get("literature_search_agent")
        if lit_agent is not None:
            coordinator_llm = getattr(lit_agent, "llm_service", None)

        resulting_state = engine.run(
            current_state,
            graph=create_workflow_graph(
                agent_registry=agent_registry,
                context_manager=context_manager,
                llm_service=coordinator_llm,
            ),
            should_pause=(lambda: control.pause_requested) if control else None,
            should_cancel=(lambda: control.cancel_requested) if control else None,
            on_event=lambda ev, data: runtime_mgr.emit(wf_id, ev, data),
        )

        self.persistence_service.persist_workflow_state(resulting_state)

        if context_manager is not None and context_manager.memory_service is not None:
            try:
                ws_id = str(resulting_state.get("workspace_id", ""))
                goal = str(resulting_state.get("goal", ""))
                completed_count = len(resulting_state.get("completed_tasks", []))
                if ws_id and goal:
                    context_manager.memory_service.store_project_memory(
                        workspace_id=ws_id,
                        key=f"workflow:{resulting_state.get('workflow_id', wf_id)}",
                        content=(
                            f"Goal: {goal} | Status: {resulting_state.get('status')} | "
                            f"Completed tasks: {completed_count}"
                        ),
                        category="WORKFLOW_SUMMARY",
                    )
                    context_manager.cache.invalidate_workspace(ws_id)
            except Exception:
                pass

        return resulting_state

    def execute_workflow(
        self,
        current_user: UserModel,
        workflow_id: UUID | str,
        max_iterations: int | None = None,
        background: bool = False,
    ) -> WorkflowState:
        """Execute workflow using WorkflowExecutionEngine & LangGraph runtime (sync or background)."""
        current_state = self.get_workflow(current_user, workflow_id)

        if not background:
            return self._run_engine_for_state(current_state, max_iterations=max_iterations)

        from app.ai.workflows.runtime_manager import get_workflow_runtime_manager
        from app.database.session import SessionLocal
        from app.platform.runtime import build_project_context_manager
        from app.repositories.workspace_repository import WorkspaceRepository
        from app.services.workspace_service import WorkspaceService

        wf_id_str = str(workflow_id)
        current_state["status"] = WorkflowStatus.RUNNING
        self.persistence_service.persist_workflow_state(current_state)

        runtime_mgr = get_workflow_runtime_manager()

        def _bg_runner(ctrl: Any) -> None:
            db = SessionLocal()
            try:
                ws_repo = WorkspaceRepository(session=db)
                ctx_mgr = build_project_context_manager(session=db)
                ws_svc = WorkspaceService(repository=ws_repo, context_manager=ctx_mgr)
                bg_service = WorkflowService(session=db, workspace_service=ws_svc)
                bg_service._run_engine_for_state(
                    current_state, max_iterations=max_iterations, control=ctrl
                )
            except Exception as exc:
                try:
                    current_state["status"] = WorkflowStatus.FAILED
                    obs = list(current_state.get("observations", []))
                    obs.append({"workflow_execution_error": str(exc)})
                    current_state["observations"] = obs
                    bg_service.persistence_service.persist_workflow_state(current_state)
                except Exception:
                    pass
                runtime_mgr.emit(
                    wf_id_str,
                    "workflow_finished",
                    {"workflow_id": wf_id_str, "status": "FAILED", "error": str(exc)},
                )
            finally:
                db.close()

        runtime_mgr.start_background(wf_id_str, _bg_runner)
        return current_state

    def pause_workflow(
        self,
        current_user: UserModel,
        workflow_id: UUID | str,
    ) -> WorkflowState:
        """Request pause for a running workflow and persist PAUSED state if idle."""
        from app.ai.workflows.runtime_manager import get_workflow_runtime_manager

        state = self.get_workflow(current_user, workflow_id)
        wf_id_str = str(workflow_id)
        runtime_mgr = get_workflow_runtime_manager()
        runtime_mgr.request_pause(wf_id_str)

        if not runtime_mgr.is_running(wf_id_str):
            state["status"] = WorkflowStatus.PAUSED
            self.persistence_service.persist_checkpoint(wf_id_str, state)
        return state

    def cancel_workflow(
        self,
        current_user: UserModel,
        workflow_id: UUID | str,
    ) -> WorkflowState:
        """Request cancellation for a workflow and persist CANCELLED state if idle."""
        from app.ai.workflows.runtime_manager import get_workflow_runtime_manager

        state = self.get_workflow(current_user, workflow_id)
        wf_id_str = str(workflow_id)
        runtime_mgr = get_workflow_runtime_manager()
        runtime_mgr.request_cancel(wf_id_str)

        if not runtime_mgr.is_running(wf_id_str):
            state["status"] = WorkflowStatus.CANCELLED
            self.persistence_service.persist_checkpoint(wf_id_str, state)
        return state

    def resume_workflow(
        self,
        current_user: UserModel,
        workflow_id: UUID | str,
        approved: bool = True,
        user_input: str | None = None,
        max_iterations: int | None = None,
        background: bool = True,
    ) -> WorkflowState:
        """Resume a PAUSED or WAITING_FOR_USER workflow with optional user feedback."""
        wf_id_str = str(workflow_id)
        state = self.get_workflow(current_user, workflow_id)
        pending = state.get("pending_approval")

        if not approved:
            if isinstance(pending, dict) and pending.get("type") == "command_execution":
                obs = list(state.get("observations", []))
                obs.append(
                    {
                        "command_denied": {
                            "command": pending.get("command"),
                            "reason": user_input or "Denied by workspace owner",
                        }
                    }
                )
                state["observations"] = obs
            state["pending_approval"] = None
            state["awaiting_approval_reason"] = None
            state["status"] = WorkflowStatus.CANCELLED
            state["user_feedback"] = user_input
            self.persistence_service.persist_checkpoint(wf_id_str, state)
            return state

        if isinstance(pending, dict) and pending.get("type") == "command_execution":
            from app.ai.agents.contracts import AgentResponse, ExecutionStatus
            from app.ai.orchestrator.dispatch import _run_coroutine
            from app.ai.tools.command_runner import WorkspaceCommandTool
            from app.ai.tools.contracts import ToolRequest
            from app.platform.context_manager.contracts import ContextPackage

            cmd = str(pending.get("command", ""))
            cwd = str(pending.get("cwd", ""))
            tool_resp = _run_coroutine(
                WorkspaceCommandTool().execute(
                    ToolRequest(
                        tool_name="run_workspace_command",
                        agent_id="workspace_owner_approved",
                        input={
                            "approved": True,
                            "command": cmd,
                            "workspace_root": cwd,
                        },
                    )
                )
            )
            obs = list(state.get("observations", []))
            obs.append(
                {
                    "approved_command_result": tool_resp.result
                    if tool_resp.success
                    else {"command": cmd, "error": tool_resp.error, **tool_resp.result}
                }
            )
            state["observations"] = obs

            cmd_agent_res = AgentResponse(
                execution_id=f"cmd_{wf_id_str[:8]}",
                agent_id="workspace_execution_tool",
                status=ExecutionStatus.COMPLETED if tool_resp.success else ExecutionStatus.FAILED,
                result={
                    "command": cmd,
                    "cwd": cwd,
                    **tool_resp.result,
                },
                error=tool_resp.error,
            )
            results_list = list(state.get("agent_results", []))
            results_list.append(cmd_agent_res)
            state["agent_results"] = results_list

            ctx_obj = state.get("context")
            if not isinstance(ctx_obj, ContextPackage):
                ctx_obj = ContextPackage()
                state["context"] = ctx_obj
            ctx_obj.metadata["command_already_resolved"] = True

        state["pending_approval"] = None
        state["status"] = WorkflowStatus.RUNNING
        state["awaiting_approval_reason"] = None
        if user_input:
            state["user_feedback"] = user_input
            obs = list(state.get("observations", []))
            obs.append({"user_feedback": user_input})
            state["observations"] = obs
        self.persistence_service.persist_workflow_state(state)

        if not background:
            return self._run_engine_for_state(state, max_iterations=max_iterations)

        return self.execute_workflow(
            current_user=current_user,
            workflow_id=workflow_id,
            max_iterations=max_iterations,
            background=background,
        )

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
