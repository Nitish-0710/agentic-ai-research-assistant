from __future__ import annotations

import json
import threading
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4
from typing import Any
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.workflow import WorkflowModel
from app.models.plan import PlanModel
from app.models.task import TaskModel
from app.models.agent_run import AgentRunModel
from app.models.evaluation import EvaluationModel
from app.models.checkpoint import CheckpointModel
from app.models.workspace import WorkspaceModel


def to_uuid(val: str | UUID | None) -> UUID:
    """Convert a string or UUID object into a valid UUID instance.

    Raises ValueError if val is None or an invalid UUID format string.
    """
    if val is None:
        raise ValueError("Identifier cannot be None")
    if isinstance(val, UUID):
        return val
    try:
        return UUID(str(val))
    except (ValueError, AttributeError, TypeError) as e:
        raise ValueError(f"Invalid UUID string format: '{val}'") from e


_checkpoint_clock_lock = threading.Lock()
_last_checkpoint_at = datetime.min.replace(tzinfo=UTC)


def _next_checkpoint_time() -> datetime:
    """Strictly increasing timestamps, so "latest checkpoint" is never a tie.

    The database default has one-second resolution on SQLite.
    """
    global _last_checkpoint_at
    with _checkpoint_clock_lock:
        _last_checkpoint_at = max(
            datetime.now(UTC), _last_checkpoint_at + timedelta(microseconds=1)
        )
        return _last_checkpoint_at


class WorkflowRepository:
    """Repository boundary for workflow state, execution, evaluation, and checkpoint persistence per TDD §54-§55."""

    def __init__(self, session: Session, auto_commit: bool = True) -> None:
        self.session = session
        self.auto_commit = auto_commit

    def _verify_workspace(self, workspace_id_input: str | UUID | None) -> UUID:
        """Verify that workspace_id is provided and corresponds to an existing WorkspaceModel.

        Fails explicitly if workspace_id is missing or invalid.
        """
        if workspace_id_input is None:
            raise ValueError(
                "workspace_id is required for persistent workflow operations"
            )
        ws_id = to_uuid(workspace_id_input)
        ws = self.session.execute(
            select(WorkspaceModel).where(WorkspaceModel.id == ws_id)
        ).scalar_one_or_none()
        if ws is None:
            raise ValueError(f"Workspace with ID '{ws_id}' does not exist")
        return ws.id

    def create_or_update_workflow(
        self,
        workflow_id: str | UUID,
        goal: str,
        status: str = "PENDING",
        iteration: int = 0,
        current_plan_id: UUID | str | None = None,
        workspace_id: str | UUID | None = None,
    ) -> WorkflowModel:
        """Create or update a WorkflowModel record."""
        wf_uuid = to_uuid(workflow_id)
        plan_uuid = to_uuid(current_plan_id) if current_plan_id else None

        stmt = select(WorkflowModel).where(WorkflowModel.id == wf_uuid)
        model = self.session.execute(stmt).scalar_one_or_none()

        if model is None:
            ws_uuid = self._verify_workspace(workspace_id)
            model = WorkflowModel(
                id=wf_uuid,
                workspace_id=ws_uuid,
                goal=goal,
                status=str(status),
                iteration=iteration,
                current_plan_id=plan_uuid,
            )
            self.session.add(model)
        else:
            if workspace_id is not None:
                ws_uuid = to_uuid(workspace_id)
                if model.workspace_id != ws_uuid:
                    raise ValueError(
                        f"Workspace mismatch: workflow belongs to '{model.workspace_id}', got '{ws_uuid}'"
                    )
            if goal:
                model.goal = goal
            model.status = str(status)
            model.iteration = iteration
            if plan_uuid is not None:
                model.current_plan_id = plan_uuid

        if self.auto_commit:
            self.session.commit()
            self.session.refresh(model)
        else:
            self.session.flush()

        return model

    def get_workflow(self, workflow_id: str | UUID) -> WorkflowModel | None:
        """Retrieve a workflow by its unique ID."""
        wf_uuid = to_uuid(workflow_id)
        stmt = select(WorkflowModel).where(WorkflowModel.id == wf_uuid)
        return self.session.execute(stmt).scalar_one_or_none()

    def list_workflows(self, workspace_id: str | UUID) -> list[WorkflowModel]:
        """List all workflows for a workspace ordered newest first."""
        ws_uuid = to_uuid(workspace_id)
        stmt = (
            select(WorkflowModel)
            .where(WorkflowModel.workspace_id == ws_uuid)
            .order_by(WorkflowModel.created_at.desc())
        )
        return list(self.session.execute(stmt).scalars().all())

    def delete_workflow(self, workflow_id: str | UUID) -> bool:
        """Delete a workflow and its cascaded records."""
        wf_model = self.get_workflow(workflow_id)
        if wf_model is None:
            return False
        self.session.delete(wf_model)
        if self.auto_commit:
            self.session.commit()
        else:
            self.session.flush()
        return True

    def save_plan(
        self,
        workflow_id: str | UUID,
        version: int,
        objective: str,
        success_criteria: list[str] | None = None,
        status: str = "ACTIVE",
    ) -> PlanModel:
        """Persist or update a PlanModel record."""
        wf_uuid = to_uuid(workflow_id)
        sc_json = json.dumps(success_criteria) if success_criteria is not None else None

        stmt = select(PlanModel).where(
            PlanModel.workflow_id == wf_uuid,
            PlanModel.version == version,
        )
        plan = self.session.execute(stmt).scalar_one_or_none()

        if plan is None:
            plan = PlanModel(
                id=uuid4(),
                workflow_id=wf_uuid,
                version=version,
                objective=objective,
                success_criteria=sc_json,
                status=status,
            )
            self.session.add(plan)
        else:
            plan.objective = objective
            plan.success_criteria = sc_json
            plan.status = status

        if self.auto_commit:
            self.session.commit()
            self.session.refresh(plan)
        else:
            self.session.flush()

        return plan

    def save_tasks(
        self,
        workflow_id: str | UUID,
        plan_id: str | UUID | None,
        tasks: list[dict[str, Any]],
    ) -> list[TaskModel]:
        """Persist or update tasks associated with a workflow/plan."""
        wf_uuid = to_uuid(workflow_id)
        pl_uuid = to_uuid(plan_id) if plan_id else None

        saved_tasks: list[TaskModel] = []
        for task_dict in tasks:
            if not isinstance(task_dict, dict):
                continue
            task_ref = task_dict.get("task_ref") or task_dict.get("id") or str(uuid4())
            objective = (
                task_dict.get("objective") or task_dict.get("description") or "Task"
            )
            status = str(task_dict.get("status", "PENDING"))
            priority = int(task_dict.get("priority", 0))

            req_caps = task_dict.get("required_capabilities") or task_dict.get(
                "capabilities"
            )
            deps = task_dict.get("dependencies")
            assigned_agent = task_dict.get("assigned_agent_id") or task_dict.get(
                "assigned_agent"
            )

            req_caps_json = json.dumps(req_caps) if req_caps is not None else None
            deps_json = json.dumps(deps) if deps is not None else None

            stmt = select(TaskModel).where(
                TaskModel.workflow_id == wf_uuid,
                TaskModel.task_ref == str(task_ref),
            )
            task_model = self.session.execute(stmt).scalar_one_or_none()

            if task_model is None:
                task_model = TaskModel(
                    id=uuid4(),
                    workflow_id=wf_uuid,
                    plan_id=pl_uuid,
                    task_ref=str(task_ref),
                    objective=objective,
                    status=status,
                    priority=priority,
                    required_capabilities=req_caps_json,
                    dependencies=deps_json,
                    assigned_agent_id=str(assigned_agent) if assigned_agent else None,
                )
                self.session.add(task_model)
            else:
                if pl_uuid is not None:
                    task_model.plan_id = pl_uuid
                task_model.objective = objective
                task_model.status = status
                task_model.priority = priority
                task_model.required_capabilities = req_caps_json
                task_model.dependencies = deps_json
                if assigned_agent:
                    task_model.assigned_agent_id = str(assigned_agent)

            saved_tasks.append(task_model)

        if self.auto_commit:
            self.session.commit()
            for tm in saved_tasks:
                self.session.refresh(tm)
        else:
            self.session.flush()

        return saved_tasks

    def save_agent_run(
        self,
        workflow_id: str | UUID,
        task_id: str | UUID | None,
        agent_id: str,
        agent_version: str | None = None,
        execution_id: str | None = None,
        status: str = "COMPLETED",
        input_data: dict[str, Any] | None = None,
        output_data: dict[str, Any] | None = None,
        error: str | None = None,
    ) -> AgentRunModel:
        """Persist or update an AgentRun execution record per TDD §55.2 with execution deduplication."""
        wf_uuid = to_uuid(workflow_id)
        tk_uuid = to_uuid(task_id) if task_id else None

        input_json = json.dumps(input_data) if input_data is not None else None
        output_json = json.dumps(output_data) if output_data is not None else None

        stmt = None
        if execution_id:
            stmt = select(AgentRunModel).where(
                AgentRunModel.workflow_id == wf_uuid,
                AgentRunModel.execution_id == str(execution_id),
            )
        elif tk_uuid and agent_id:
            stmt = select(AgentRunModel).where(
                AgentRunModel.workflow_id == wf_uuid,
                AgentRunModel.task_id == tk_uuid,
                AgentRunModel.agent_id == str(agent_id),
            )

        agent_run = (
            self.session.execute(stmt).scalar_one_or_none()
            if stmt is not None
            else None
        )

        if agent_run is None:
            agent_run = AgentRunModel(
                id=uuid4(),
                workflow_id=wf_uuid,
                task_id=tk_uuid,
                agent_id=str(agent_id),
                agent_version=agent_version,
                execution_id=str(execution_id) if execution_id else None,
                status=str(status),
                input_data=input_json,
                output_data=output_json,
                error=error,
            )
            self.session.add(agent_run)
        else:
            agent_run.status = str(status)
            if input_json is not None:
                agent_run.input_data = input_json
            if output_json is not None:
                agent_run.output_data = output_json
            if error is not None:
                agent_run.error = error
            if agent_version is not None:
                agent_run.agent_version = agent_version

        if self.auto_commit:
            self.session.commit()
            self.session.refresh(agent_run)
        else:
            self.session.flush()

        return agent_run

    def save_evaluation(
        self,
        workflow_id: str | UUID,
        iteration: int,
        goal_completed: bool,
        progress_score: float | None = None,
        unmet_criteria: list[str] | None = None,
        recommendations: str | list[str] | None = None,
        verdict: str | None = None,
    ) -> EvaluationModel:
        """Persist or update a workflow Evaluation record per TDD §54.7 with iteration deduplication."""
        wf_uuid = to_uuid(workflow_id)
        unmet_json = json.dumps(unmet_criteria) if unmet_criteria is not None else None
        rec_text = (
            json.dumps(recommendations)
            if isinstance(recommendations, (list, dict))
            else recommendations
        )

        stmt = select(EvaluationModel).where(
            EvaluationModel.workflow_id == wf_uuid,
            EvaluationModel.iteration == iteration,
        )
        eval_model = self.session.execute(stmt).scalar_one_or_none()

        if eval_model is None:
            eval_model = EvaluationModel(
                id=uuid4(),
                workflow_id=wf_uuid,
                iteration=iteration,
                goal_completed=goal_completed,
                progress_score=progress_score,
                unmet_criteria=unmet_json,
                recommendations=rec_text,
                verdict=verdict,
            )
            self.session.add(eval_model)
        else:
            eval_model.goal_completed = goal_completed
            eval_model.progress_score = progress_score
            eval_model.unmet_criteria = unmet_json
            eval_model.recommendations = rec_text
            eval_model.verdict = verdict

        if self.auto_commit:
            self.session.commit()
            self.session.refresh(eval_model)
        else:
            self.session.flush()

        return eval_model

    def save_checkpoint(
        self,
        workflow_id: str | UUID,
        iteration: int,
        state_snapshot: dict[str, Any],
        status: str = "RUNNING",
        checkpoint_id: str | UUID | None = None,
    ) -> CheckpointModel:
        """Persist a recoverable CheckpointModel record per TDD §54.8."""
        wf_uuid = to_uuid(workflow_id)
        cp_uuid = to_uuid(checkpoint_id) if checkpoint_id else uuid4()
        snapshot_json = json.dumps(state_snapshot, default=lambda value: value.__dict__)

        stmt = select(CheckpointModel).where(CheckpointModel.id == cp_uuid)
        cp_model = self.session.execute(stmt).scalar_one_or_none()

        if cp_model is None:
            cp_model = CheckpointModel(
                id=cp_uuid,
                workflow_id=wf_uuid,
                iteration=iteration,
                state_snapshot=snapshot_json,
                status=str(status),
                created_at=_next_checkpoint_time(),
            )
            self.session.add(cp_model)
        else:
            cp_model.iteration = iteration
            cp_model.state_snapshot = snapshot_json
            cp_model.status = str(status)

        if self.auto_commit:
            self.session.commit()
            self.session.refresh(cp_model)
        else:
            self.session.flush()

        return cp_model

    def get_checkpoint(
        self,
        workflow_id: str | UUID,
        iteration: int | None = None,
    ) -> CheckpointModel | None:
        """Retrieve a specific checkpoint by iteration, or the latest checkpoint."""
        wf_uuid = to_uuid(workflow_id)
        if iteration is not None:
            stmt = (
                select(CheckpointModel)
                .where(
                    CheckpointModel.workflow_id == wf_uuid,
                    CheckpointModel.iteration == iteration,
                )
                .order_by(CheckpointModel.created_at.desc())
            )
            return self.session.execute(stmt).scalars().first()

        stmt = (
            select(CheckpointModel)
            .where(CheckpointModel.workflow_id == wf_uuid)
            .order_by(
                CheckpointModel.created_at.desc(), CheckpointModel.iteration.desc()
            )
        )
        return self.session.execute(stmt).scalars().first()

    def list_checkpoints(self, workflow_id: str | UUID) -> list[CheckpointModel]:
        """List all checkpoints for a workflow in chronological order."""
        wf_uuid = to_uuid(workflow_id)
        stmt = (
            select(CheckpointModel)
            .where(CheckpointModel.workflow_id == wf_uuid)
            .order_by(CheckpointModel.created_at.asc(), CheckpointModel.iteration.asc())
        )
        return list(self.session.execute(stmt).scalars().all())
