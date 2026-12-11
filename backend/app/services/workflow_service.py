from __future__ import annotations

import logging
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from uuid import UUID, uuid4
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.run_context import live_label, live_sink
from app.ai.workflows.checkpoints import WorkflowCheckpointer, WorkflowCheckpoint
from app.ai.workflows.execution import WorkflowExecutionEngine
from app.ai.workflows.graph import create_workflow_graph
from app.ai.workflows.hydration import hydrate_state
from app.ai.workflows.persistence import WorkflowPersistenceService
from app.ai.workflows.state import (
    WorkflowState,
    WorkflowStatus,
    create_initial_workflow_state,
)
from app.api.dependencies.auth import verify_workspace_ownership
from app.models.user import UserModel
from app.models.workflow import WorkflowModel
from app.platform.workspace.validation import WorkspaceNotFoundError
from app.repositories.workflow_repository import WorkflowRepository, to_uuid
from app.services.workspace_service import WorkspaceService

logger = logging.getLogger(__name__)

IN_FLIGHT_STATUSES = (
    WorkflowStatus.RUNNING,
    WorkflowStatus.PLANNING,
    WorkflowStatus.EVALUATING,
    WorkflowStatus.REPLANNING,
)
TERMINAL_STATUSES = (
    WorkflowStatus.COMPLETED,
    WorkflowStatus.FAILED,
    WorkflowStatus.CANCELLED,
)


def _conflict(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)


def recover_interrupted_workflows(session: Session) -> int:
    """Pause runs that a previous process left in flight, so they can be resumed.

    Call only at startup, before any run has been started in this process.
    """
    persistence = WorkflowPersistenceService(session=session)
    stuck = session.execute(
        select(WorkflowModel.id).where(
            WorkflowModel.status.in_([s.value for s in IN_FLIGHT_STATUSES])
        )
    ).scalars()

    recovered = 0
    for wf_id in list(stuck):
        try:
            state = persistence.restore_workflow_state(str(wf_id))
            if state is None:
                continue
            state["status"] = WorkflowStatus.PAUSED
            state["observations"] = [
                *state.get("observations", []),
                {"interrupted": "The app closed while this run was in progress."},
            ]
            persistence.persist_checkpoint(str(wf_id), state)
            recovered += 1
        except Exception:
            session.rollback()
            logger.warning("Could not recover workflow %s", wf_id, exc_info=True)
    return recovered


def _draft_excerpt(state: WorkflowState) -> str:
    from app.ai.export.service import NoDraftError, latest_draft

    try:
        draft = latest_draft(state.get("agent_results", []))
    except NoDraftError:
        return ""
    return f" | Draft begins: {str(draft.get('body') or draft['written_text'])[:500]}"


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

        from app.ai.workflows.runtime_manager import get_workflow_runtime_manager

        if get_workflow_runtime_manager().is_running(str(wf_uuid)):
            raise _conflict("This chat is still running. Cancel it before deleting.")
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
        # a full paper runs a dozen agents and takes a local model a while
        iterations_limit = max_iterations if max_iterations is not None else 40
        engine = WorkflowExecutionEngine(
            checkpointer=checkpointer,
            max_iterations=iterations_limit,
            max_execution_seconds=3600.0,
            max_total_tokens=500_000,
            max_api_calls=60,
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

        def _on_event(event: str, data: dict[str, Any]) -> None:
            if control is not None and event == "workflow_finished":
                return  # published by the runtime manager once the run is released
            runtime_mgr.emit(wf_id, event, data)

        live = live_sink.set(
            lambda label, text: runtime_mgr.emit(
                wf_id, "model_text", {"label": label, "text": text}
            )
        )
        resulting_state = engine.run(
            current_state,
            graph=create_workflow_graph(
                agent_registry=agent_registry,
                context_manager=context_manager,
                llm_service=coordinator_llm,
            ),
            should_pause=(lambda: control.pause_requested) if control else None,
            should_cancel=(lambda: control.cancel_requested) if control else None,
            on_event=_on_event,
        )
        live_sink.reset(live)
        live_label.set(None)

        self.persistence_service.persist_checkpoint(wf_id, resulting_state)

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
                            f"{_draft_excerpt(resulting_state)}"
                        ),
                        category="WORKFLOW_SUMMARY",
                    )
                    context_manager.cache.invalidate_workspace(ws_id)
            except Exception:
                logger.warning("Could not store run summary", exc_info=True)

        return resulting_state

    def execute_workflow(
        self,
        current_user: UserModel,
        workflow_id: UUID | str,
        max_iterations: int | None = None,
        background: bool = False,
    ) -> WorkflowState:
        """Execute workflow using WorkflowExecutionEngine & LangGraph runtime (sync or background)."""
        from app.ai.workflows.runtime_manager import get_workflow_runtime_manager

        state = self.get_workflow(current_user, workflow_id)
        wf_id = str(workflow_id)
        runtime_mgr = get_workflow_runtime_manager()
        if state.get("status") == WorkflowStatus.WAITING_FOR_USER:
            raise _conflict("This run is waiting for approval. Approve or deny it.")

        control = runtime_mgr.claim(wf_id)
        if control is None:
            return state  # already running

        try:
            state["status"] = WorkflowStatus.RUNNING
            self.persistence_service.persist_checkpoint(wf_id, state)
        except BaseException:
            runtime_mgr.release(control)
            raise

        return self._start_run(control, state, max_iterations, background)

    def _start_run(
        self,
        control: Any,
        state: WorkflowState,
        max_iterations: int | None,
        background: bool,
        approved_command: dict[str, Any] | None = None,
    ) -> WorkflowState:
        """Run a claimed workflow, here or in a worker thread."""
        from app.ai.workflows.runtime_manager import get_workflow_runtime_manager
        from app.database.session import SessionLocal
        from app.platform.runtime import build_project_context_manager
        from app.repositories.workspace_repository import WorkspaceRepository
        from app.services.workspace_service import WorkspaceService

        runtime_mgr = get_workflow_runtime_manager()

        if not background:
            try:
                return self._advance(state, max_iterations, approved_command, None)
            finally:
                runtime_mgr.release(control)

        wf_id = str(state["workflow_id"])
        # The worker mutates its own copy; the caller serialises the other one.
        worker_state = WorkflowState(**state)

        def _bg_runner(ctrl: Any) -> dict[str, Any]:
            db = SessionLocal()
            try:
                service = WorkflowService(
                    session=db,
                    workspace_service=WorkspaceService(
                        repository=WorkspaceRepository(session=db),
                        context_manager=build_project_context_manager(session=db),
                    ),
                )
                result = service._advance(
                    worker_state, max_iterations, approved_command, ctrl
                )
                return {
                    "workflow_id": wf_id,
                    "status": str(result.get("status", "")),
                    "iteration": result.get("iteration", 0),
                }
            except Exception as exc:
                logger.exception("Workflow %s failed", wf_id)
                db.rollback()
                worker_state["status"] = WorkflowStatus.FAILED
                worker_state["observations"] = [
                    *worker_state.get("observations", []),
                    {"workflow_execution_error": str(exc)},
                ]
                try:
                    WorkflowPersistenceService(session=db).persist_checkpoint(
                        wf_id, worker_state
                    )
                except Exception:
                    logger.exception("Could not record failure of %s", wf_id)
                return {"workflow_id": wf_id, "status": "FAILED", "error": str(exc)}
            finally:
                db.close()

        runtime_mgr.start_claimed(control, _bg_runner)
        return state

    def _advance(
        self,
        state: WorkflowState,
        max_iterations: int | None,
        approved_command: dict[str, Any] | None,
        control: Any | None,
    ) -> WorkflowState:
        if approved_command is not None:
            should_cancel = (lambda: control.cancel_requested) if control else None
            self._run_approved_command(state, approved_command, should_cancel)
        return self._run_engine_for_state(
            state, max_iterations=max_iterations, control=control
        )

    def _run_approved_command(
        self,
        state: WorkflowState,
        pending: dict[str, Any],
        should_cancel: Callable[[], bool] | None,
    ) -> None:
        """Run the command the owner approved and record its output in the state."""
        from app.ai.agents.contracts import AgentResponse, ExecutionStatus
        from app.ai.orchestrator.dispatch import _run_coroutine
        from app.ai.tools.command_runner import WorkspaceCommandTool
        from app.ai.tools.contracts import ToolRequest
        from app.platform.context_manager.contracts import ContextPackage

        wf_id = str(state["workflow_id"])
        cmd = str(pending.get("command", ""))
        cwd = str(pending.get("cwd", ""))
        tool_resp = _run_coroutine(
            WorkspaceCommandTool().execute(
                ToolRequest(
                    tool_name="run_workspace_command",
                    agent_id="workspace_owner_approved",
                    input={"approved": True, "command": cmd, "workspace_root": cwd},
                    metadata={"should_cancel": should_cancel},
                )
            )
        )

        output = {"command": cmd, "cwd": cwd, **tool_resp.result}
        state["observations"] = [
            *state.get("observations", []),
            {
                "approved_command_result": output
                if tool_resp.success
                else {**output, "error": tool_resp.error}
            },
        ]
        state["agent_results"] = [
            *state.get("agent_results", []),
            AgentResponse(
                execution_id=f"cmd_{uuid4().hex[:8]}",
                agent_id="workspace_execution_tool",
                status=ExecutionStatus.COMPLETED
                if tool_resp.success
                else ExecutionStatus.FAILED,
                result=output,
                error=tool_resp.error,
            ),
        ]
        context = state.get("context")
        if not isinstance(context, ContextPackage):
            context = ContextPackage()
            state["context"] = context
        context.metadata["command_already_resolved"] = True
        self.persistence_service.persist_checkpoint(wf_id, state)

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

        if runtime_mgr.is_running(wf_id_str):
            runtime_mgr.request_pause(wf_id_str)
        elif state.get("status") not in (
            *TERMINAL_STATUSES,
            # pausing here would let "Resume" run a command nobody approved
            WorkflowStatus.WAITING_FOR_USER,
        ):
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

        if runtime_mgr.is_running(wf_id_str):
            runtime_mgr.request_cancel(wf_id_str)
        else:
            state["status"] = WorkflowStatus.CANCELLED
            state["pending_approval"] = None
            state["awaiting_approval_reason"] = None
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
        from app.ai.workflows.runtime_manager import get_workflow_runtime_manager

        wf_id_str = str(workflow_id)
        state = self.get_workflow(current_user, workflow_id)
        runtime_mgr = get_workflow_runtime_manager()
        if state.get("status") not in (
            WorkflowStatus.PAUSED,
            WorkflowStatus.WAITING_FOR_USER,
        ):
            raise _conflict("This run is not paused or waiting for approval.")

        control = runtime_mgr.claim(wf_id_str)
        if control is None:
            raise _conflict("This run is already in progress.")

        try:
            pending = state.get("pending_approval")
            command = (
                pending
                if isinstance(pending, dict)
                and pending.get("type") == "command_execution"
                else None
            )
            state["pending_approval"] = None
            state["awaiting_approval_reason"] = None
            if approved and isinstance(pending, dict) and pending.get("type") == "outline":
                # the owner's edited outline is what the writing agent follows
                if user_input and user_input.strip():
                    for response in state.get("agent_results", []):
                        if getattr(response, "agent_id", "") == "outline_agent":
                            response.result["outline"] = user_input.strip()
                user_input = None
            if user_input:
                state["user_feedback"] = user_input

            if not approved:
                if command is not None:
                    state["observations"] = [
                        *state.get("observations", []),
                        {
                            "command_denied": {
                                "command": command.get("command"),
                                "reason": user_input or "Denied by workspace owner",
                            }
                        },
                    ]
                state["status"] = WorkflowStatus.CANCELLED
                self.persistence_service.persist_checkpoint(wf_id_str, state)
                runtime_mgr.release(control)
                return state

            state["status"] = WorkflowStatus.RUNNING
            if user_input:
                state["observations"] = [
                    *state.get("observations", []),
                    {"user_feedback": user_input},
                ]
            self.persistence_service.persist_checkpoint(wf_id_str, state)
        except BaseException:
            runtime_mgr.release(control)
            raise

        return self._start_run(control, state, max_iterations, background, command)

    def revise_workflow(
        self,
        current_user: UserModel,
        workflow_id: UUID | str,
        instruction: str,
    ) -> WorkflowState:
        """Propose a change to the draft; nothing changes until it is accepted."""
        from app.ai.export.service import NoDraftError, latest_draft
        from app.ai.orchestrator.dispatch import _run_coroutine
        from app.ai.revision import RevisionError

        wf_id = str(workflow_id)
        with self._exclusive(current_user, wf_id) as state:
            try:
                draft = latest_draft(state.get("agent_results", []))
                state["pending_revision"] = _run_coroutine(
                    self._propose(state, draft, instruction)
                )
            except (NoDraftError, RevisionError) as exc:
                raise _conflict(str(exc)) from exc
            self.persistence_service.persist_checkpoint(wf_id, state)
        return state

    async def _propose(
        self, state: WorkflowState, draft: dict[str, Any], instruction: str
    ) -> dict[str, Any]:
        from app.ai.agents.contracts import AgentRequest, AgentResponse, ExecutionStatus
        from app.ai.evidence.ledger import build_ledger
        from app.ai.orchestrator.registry import get_default_agent_registry
        from app.ai.revision import (
            RevisionError,
            evidence_for_edit,
            revise,
            revised_draft,
            wants_new_papers,
        )
        from app.platform.context_manager.contracts import ContextPackage

        registry = get_default_agent_registry()
        context = state.get("context")
        documents = context.documents if isinstance(context, ContextPackage) else []
        results = list(state.get("agent_results", []))
        before = build_ledger(results, documents)

        search: AgentResponse | None = None
        if wants_new_papers(instruction):
            agent = registry.get("literature_search_agent")
            found = await agent.execute(
                AgentRequest(
                    workflow_id=str(state["workflow_id"]),
                    task_id="revision_search",
                    execution_id=f"search_{uuid4().hex[:8]}",
                    agent_id=agent.agent_id,
                    objective=f"{instruction}. Topic: {state.get('goal', '')}",
                    context=ContextPackage(metadata={"evidence": before}),
                    allowed_tools=["academic_search"],
                )
            )
            if found.status != ExecutionStatus.COMPLETED or not found.result.get("papers"):
                raise RevisionError(found.error or "The search found no papers.")
            search = found
            results = [*results, found]

        ledger = build_ledger(results, documents)
        known = {entry["id"] for entry in before}
        new_ids = [entry["id"] for entry in ledger if entry["id"] not in known]
        shown = evidence_for_edit(str(draft.get("body", "")), ledger, new_ids)

        llm = registry.get("writing_agent").llm_service
        revision = await revise(
            llm, str(draft.get("body") or draft["written_text"]), instruction, shown
        )
        return {
            "instruction": instruction,
            "before": revision.before,
            "after": revision.after,
            "result": revised_draft(draft, revision, shown, instruction),
            "search": search,
        }

    def resolve_revision(
        self,
        current_user: UserModel,
        workflow_id: UUID | str,
        accept: bool,
    ) -> WorkflowState:
        """Accept or discard the proposed change. Earlier drafts stay in history."""
        from app.ai.agents.contracts import AgentResponse, ExecutionStatus

        wf_id = str(workflow_id)
        with self._exclusive(current_user, wf_id) as state:
            proposal = state.get("pending_revision")
            if not proposal:
                raise _conflict("There is no proposed change to resolve.")
            if accept:
                results = list(state.get("agent_results", []))
                if proposal.get("search"):
                    results.append(proposal["search"])
                results.append(
                    AgentResponse(
                        execution_id=f"rev_{uuid4().hex[:8]}",
                        agent_id="writing_agent",
                        status=ExecutionStatus.COMPLETED,
                        result=proposal["result"],
                    )
                )
                state["agent_results"] = hydrate_state({"agent_results": results})[
                    "agent_results"
                ]
                if state.get("draft_file"):
                    self._write_draft_file(state)
            state["pending_revision"] = None
            self.persistence_service.persist_checkpoint(wf_id, state)
        return state

    @contextmanager
    def _exclusive(
        self, current_user: UserModel, workflow_id: str
    ) -> Iterator[WorkflowState]:
        """The workflow's state, with no run or other change happening to it."""
        from app.ai.workflows.runtime_manager import get_workflow_runtime_manager

        self.get_workflow(current_user, workflow_id)  # authorise before claiming
        runtime_mgr = get_workflow_runtime_manager()
        control = runtime_mgr.claim(workflow_id)
        if control is None:
            raise _conflict("This chat is busy. Wait for it to finish.")
        try:
            state = self.get_workflow(current_user, workflow_id)
            if state.get("status") not in (
                WorkflowStatus.COMPLETED,
                WorkflowStatus.FAILED,
            ):
                raise _conflict("Finish this run before changing its draft.")
            yield state
        finally:
            runtime_mgr.release(control)

    def export_workflow(
        self,
        current_user: UserModel,
        workflow_id: UUID | str,
    ) -> list[str]:
        """Write the run's draft into its workspace as .tex, .bib and .docx."""
        from app.ai.export.service import NoDraftError, export_draft

        state = self.get_workflow(current_user, workflow_id)
        files = self.workspace_service.get_file_access(to_uuid(state["workspace_id"]))
        try:
            return export_draft(
                str(state.get("goal", "")), list(state.get("agent_results", [])), files
            )
        except NoDraftError as exc:
            raise _conflict(str(exc)) from exc
        except OSError as exc:
            raise _conflict(f"Could not write the export: {exc}") from exc

    def save_draft_file(
        self,
        current_user: UserModel,
        workflow_id: UUID | str,
    ) -> WorkflowState:
        """Put the draft in the workspace so it can be opened in the editor."""
        wf_id = str(workflow_id)
        with self._exclusive(current_user, wf_id) as state:
            self._write_draft_file(state)
            self.persistence_service.persist_checkpoint(wf_id, state)
        return state

    def _write_draft_file(self, state: WorkflowState) -> None:
        from app.ai.export.service import NoDraftError, save_draft

        files = self.workspace_service.get_file_access(to_uuid(state["workspace_id"]))
        try:
            state["draft_file"] = save_draft(
                str(state.get("goal", "")),
                list(state.get("agent_results", [])),
                files,
                state.get("draft_file"),
            )
        except NoDraftError as exc:
            raise _conflict(str(exc)) from exc
        except OSError as exc:
            raise _conflict(f"Could not write the draft: {exc}") from exc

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

        from app.ai.workflows.runtime_manager import get_workflow_runtime_manager

        if get_workflow_runtime_manager().is_running(str(workflow_id)):
            raise _conflict("This run is still in progress. Cancel it first.")

        restored_state = engine.restore_from_checkpoint(str(workflow_id), iteration)
        if restored_state is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Unable to restore state for workflow '{workflow_id}' from checkpoint",
            )

        if restored_state.get("status") in IN_FLIGHT_STATUSES:
            restored_state["status"] = WorkflowStatus.PAUSED
        self.persistence_service.persist_checkpoint(str(workflow_id), restored_state)

        return restored_state
