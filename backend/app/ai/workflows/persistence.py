from __future__ import annotations

import json
from typing import Any, Callable

from sqlalchemy.orm import Session

from app.ai.workflows.checkpoints import WorkflowCheckpoint
from app.ai.workflows.hydration import hydrate_state
from app.ai.workflows.state import WorkflowState, WorkflowStatus
from app.database.session import SessionLocal
from app.repositories.workflow_repository import WorkflowRepository


class WorkflowPersistenceService:
    """High-level service boundary for workflow state, plan, task, run, evaluation,
    and checkpoint database persistence per TDD §54–§55.

    Isolates database operations from agents and node logic.
    """

    def __init__(
        self,
        session_factory: Callable[[], Session] | None = None,
        session: Session | None = None,
    ) -> None:
        self.session_factory = session_factory
        self.session = session

    def _get_session(self) -> Session:
        """Obtain a database session instance."""
        if self.session is not None:
            return self.session
        if self.session_factory is not None:
            return self.session_factory()
        return SessionLocal()

    def persist_workflow_state(self, state: WorkflowState) -> None:
        """Persist or synchronize full WorkflowState into relational tables:
        workflows, plans, tasks, agent_runs, evaluations.
        """
        workflow_id = state.get("workflow_id")
        if not workflow_id:
            raise ValueError("workflow_id is required in WorkflowState for persistence")

        workspace_id = state.get("workspace_id")
        goal = state.get("goal", "")
        status = str(state.get("status", WorkflowStatus.PENDING))
        iteration = int(state.get("iteration", 0))

        db_session = self._get_session()
        should_close = self.session is None and self.session_factory is None
        try:
            repo = WorkflowRepository(db_session)

            # 1. Create/update Workflow record FIRST to satisfy foreign key constraints for plans
            wf_model = repo.create_or_update_workflow(
                workflow_id=workflow_id,
                goal=goal,
                status=status,
                iteration=iteration,
                workspace_id=workspace_id,
            )

            # 2. Persist Plan if present in state
            current_plan = state.get("current_plan")
            if isinstance(current_plan, dict) and current_plan:
                plan_version = int(current_plan.get("version", 1))
                plan_obj = current_plan.get("objective") or goal
                plan_sc = current_plan.get("success_criteria") or state.get("success_criteria", [])
                plan_status = str(current_plan.get("status", "ACTIVE"))

                plan_model = repo.save_plan(
                    workflow_id=workflow_id,
                    version=plan_version,
                    objective=plan_obj,
                    success_criteria=plan_sc,
                    status=plan_status,
                )
                # Link plan to workflow
                wf_model = repo.create_or_update_workflow(
                    workflow_id=workflow_id,
                    goal=goal,
                    status=status,
                    iteration=iteration,
                    current_plan_id=plan_model.id,
                    workspace_id=workspace_id,
                )

            # 3. Sync Tasks
            tasks_to_sync: list[dict[str, Any]] = []
            pending_tasks = state.get("pending_tasks", [])
            completed_tasks = state.get("completed_tasks", [])
            current_task = state.get("current_task")

            if isinstance(pending_tasks, list):
                for t in pending_tasks:
                    if isinstance(t, dict):
                        tasks_to_sync.append(t)
            if isinstance(completed_tasks, list):
                for t in completed_tasks:
                    if isinstance(t, dict):
                        tasks_to_sync.append(t)
            if isinstance(current_task, dict) and current_task:
                tasks_to_sync.append(current_task)

            if tasks_to_sync:
                repo.save_tasks(
                    workflow_id=workflow_id,
                    plan_id=wf_model.current_plan_id,
                    tasks=tasks_to_sync,
                )

            # 4. Sync Agent Runs (deduplicated by repo)
            agent_results = state.get("agent_results", [])
            if isinstance(agent_results, list):
                for res in agent_results:
                    if isinstance(res, dict):
                        agent_id = res.get("agent_id", "unknown_agent")
                        exec_id = res.get("execution_id")
                        agent_ver = res.get("agent_version")
                        run_status = res.get("status", "COMPLETED")
                        input_data = res.get("input_data")
                        out_data = res.get("output_data") or res.get("result")
                        err = res.get("error")
                        task_id = res.get("task_id")

                        repo.save_agent_run(
                            workflow_id=workflow_id,
                            task_id=task_id,
                            agent_id=agent_id,
                            agent_version=agent_ver,
                            execution_id=exec_id,
                            status=run_status,
                            input_data=input_data if isinstance(input_data, dict) else None,
                            output_data=out_data if isinstance(out_data, dict) else {"result": str(out_data)},
                            error=str(err) if err else None,
                        )
                    elif hasattr(res, "agent_id"):
                        repo.save_agent_run(
                            workflow_id=workflow_id,
                            task_id=getattr(res, "task_id", None),
                            agent_id=getattr(res, "agent_id", "unknown_agent"),
                            execution_id=getattr(res, "execution_id", None),
                            status=str(getattr(res, "status", "COMPLETED")),
                            output_data={"result": getattr(res, "result", None)},
                            error=getattr(res, "error", None),
                        )

            # 5. Sync Evaluations (deduplicated by iteration in repo)
            evaluations = state.get("evaluations", [])
            if isinstance(evaluations, list):
                for idx, ev in enumerate(evaluations):
                    if isinstance(ev, dict):
                        repo.save_evaluation(
                            workflow_id=workflow_id,
                            iteration=ev.get("iteration", idx + 1),
                            goal_completed=bool(ev.get("goal_completed", False)),
                            progress_score=ev.get("progress_score"),
                            unmet_criteria=ev.get("unmet_criteria"),
                            recommendations=ev.get("recommendations"),
                            verdict=ev.get("verdict"),
                        )
        finally:
            if should_close:
                db_session.close()

    def persist_checkpoint(
        self, workflow_id: str, state: WorkflowState, checkpoint_id: str | None = None
    ) -> Any:
        """Persist full state and checkpoint record into database."""
        # Sync state entities first
        self.persist_workflow_state(state)

        db_session = self._get_session()
        should_close = self.session is None and self.session_factory is None
        try:
            repo = WorkflowRepository(db_session)
            iteration = int(state.get("iteration", 0))
            status = str(state.get("status", WorkflowStatus.RUNNING))

            snapshot = dict(state)
            return repo.save_checkpoint(
                workflow_id=workflow_id,
                iteration=iteration,
                state_snapshot=snapshot,
                status=status,
                checkpoint_id=checkpoint_id,
            )
        finally:
            if should_close:
                db_session.close()

    def get_checkpoint(
        self, workflow_id: str, iteration: int | None = None
    ) -> WorkflowCheckpoint | None:
        """Retrieve a specific checkpoint by iteration, or the latest checkpoint as a WorkflowCheckpoint dataclass."""
        db_session = self._get_session()
        should_close = self.session is None and self.session_factory is None
        try:
            repo = WorkflowRepository(db_session)
            model = repo.get_checkpoint(workflow_id, iteration)
            if model is None:
                return None

            snapshot = json.loads(model.state_snapshot)
            return WorkflowCheckpoint(
                id=str(model.id),
                workflow_id=str(model.workflow_id),
                iteration=model.iteration,
                state_snapshot=snapshot,
                status=model.status,
                created_at=model.created_at,
            )
        finally:
            if should_close:
                db_session.close()

    def list_checkpoints(self, workflow_id: str) -> list[WorkflowCheckpoint]:
        """List all checkpoints for a workflow as WorkflowCheckpoint dataclass instances."""
        db_session = self._get_session()
        should_close = self.session is None and self.session_factory is None
        try:
            repo = WorkflowRepository(db_session)
            models = repo.list_checkpoints(workflow_id)
            res: list[WorkflowCheckpoint] = []
            for model in models:
                snapshot = json.loads(model.state_snapshot)
                res.append(
                    WorkflowCheckpoint(
                        id=str(model.id),
                        workflow_id=str(model.workflow_id),
                        iteration=model.iteration,
                        state_snapshot=snapshot,
                        status=model.status,
                        created_at=model.created_at,
                    )
                )
            return res
        finally:
            if should_close:
                db_session.close()

    def restore_workflow_state(
        self, workflow_id: str, iteration: int | None = None
    ) -> WorkflowState | None:
        """Restore WorkflowState from database checkpoint snapshot per TDD §54.8."""
        cp = self.get_checkpoint(workflow_id, iteration)
        if cp is None:
            return None
        return hydrate_state(cp.state_snapshot)
