"""Run state, approval, cancel and restart behaviour."""

from __future__ import annotations

import asyncio
import sys
import time
from uuid import uuid4

import pytest
from app.ai.agents.contracts import AgentResponse, ExecutionStatus
from app.ai.tools.command_runner import WorkspaceCommandTool
from app.ai.tools.contracts import ToolRequest
from app.core.run_context import WorkflowCancelled, cancel_check, run_cancellable
from app.ai.workflows.runtime_manager import get_workflow_runtime_manager
from app.ai.workflows.state import WorkflowStatus
from app.core.security import create_access_token
from app.database.session import SessionLocal
from app.main import create_app
from app.repositories.user_repository import UserRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.services.workflow_service import WorkflowService, recover_interrupted_workflows
from app.services.workspace_service import WorkspaceService
from fastapi import HTTPException
from fastapi.testclient import TestClient


@pytest.fixture
def env(tmp_path):
    session = SessionLocal()
    user = UserRepository(session).create(f"{uuid4().hex}@example.com", "hashed")
    workspaces = WorkspaceService(repository=WorkspaceRepository(session))
    workspace = workspaces.register_workspace(
        name="Lifecycle", root_path=str(tmp_path), owner_id=user.id
    )
    service = WorkflowService(session=session, workspace_service=workspaces)
    workflow_id = service.create_workflow(user, workspace.id, "Lifecycle")["workflow_id"]
    yield service, user, workflow_id, tmp_path
    session.close()


def _set_state(service, workflow_id, **changes):
    state = service.persistence_service.restore_workflow_state(str(workflow_id))
    state.update(changes)
    service.persistence_service.persist_checkpoint(str(workflow_id), state)


def _await_approval(service, workflow_id, root, command="echo harness_marker"):
    _set_state(
        service,
        workflow_id,
        status=WorkflowStatus.WAITING_FOR_USER,
        pending_approval={
            "type": "command_execution",
            "command": command,
            "cwd": str(root),
        },
    )


def _wait_until_idle(workflow_id, timeout=30.0):
    manager = get_workflow_runtime_manager()
    deadline = time.monotonic() + timeout
    while manager.is_running(str(workflow_id)):
        assert time.monotonic() < deadline, "run did not finish"
        time.sleep(0.05)


def test_rapid_checkpoints_return_the_newest_state(env):
    service, user, workflow_id, _ = env
    for number in range(1, 8):
        _set_state(service, workflow_id, observations=[{"number": number}])
        assert service.get_workflow(user, workflow_id)["observations"] == [
            {"number": number}
        ]


def test_restored_state_keeps_typed_results(env):
    service, user, workflow_id, _ = env
    _set_state(
        service,
        workflow_id,
        agent_results=[
            AgentResponse("e1", "writing_agent", ExecutionStatus.COMPLETED, {"a": 1})
        ],
    )
    restored = service.get_workflow(user, workflow_id)
    assert restored["agent_results"][0].status is ExecutionStatus.COMPLETED
    assert restored["status"] is WorkflowStatus.PENDING


def test_background_approval_keeps_command_output(env):
    service, user, workflow_id, root = env
    _await_approval(service, workflow_id, root)

    returned = service.resume_workflow(user, workflow_id, approved=True)
    assert returned["status"] == WorkflowStatus.RUNNING
    _wait_until_idle(workflow_id)

    service.session.expire_all()
    final = service.get_workflow(user, workflow_id)
    assert final["pending_approval"] is None
    assert final["status"] == WorkflowStatus.COMPLETED
    outputs = [
        r.result["stdout"]
        for r in final["agent_results"]
        if r.agent_id == "workspace_execution_tool"
    ]
    assert outputs and "harness_marker" in outputs[0]


def test_command_cannot_be_approved_twice_or_bypassed(env):
    service, user, workflow_id, root = env
    _await_approval(service, workflow_id, root)

    # none of these may start or discard the run that is waiting for approval
    assert service.pause_workflow(user, workflow_id)["status"] == (
        WorkflowStatus.WAITING_FOR_USER
    )
    with pytest.raises(HTTPException) as blocked:
        service.execute_workflow(user, workflow_id)
    assert blocked.value.status_code == 409

    service.resume_workflow(user, workflow_id, approved=True, background=False)
    with pytest.raises(HTTPException) as repeated:
        service.resume_workflow(user, workflow_id, approved=True, background=False)
    assert repeated.value.status_code == 409


def test_denied_command_never_runs(env):
    service, user, workflow_id, root = env
    _await_approval(service, workflow_id, root, command="echo x > denied.txt")

    result = service.resume_workflow(user, workflow_id, approved=False)

    assert result["status"] == WorkflowStatus.CANCELLED
    assert result["pending_approval"] is None
    assert not (root / "denied.txt").exists()
    assert not get_workflow_runtime_manager().is_running(str(workflow_id))


def test_interrupted_run_becomes_resumable(env):
    service, user, workflow_id, _ = env
    _set_state(service, workflow_id, status=WorkflowStatus.RUNNING)

    assert recover_interrupted_workflows(service.session) >= 1

    assert service.get_workflow(user, workflow_id)["status"] == WorkflowStatus.PAUSED


def test_running_workflow_cannot_be_deleted(env):
    service, user, workflow_id, _ = env
    manager = get_workflow_runtime_manager()
    control = manager.claim(str(workflow_id))
    try:
        assert manager.claim(str(workflow_id)) is None
        with pytest.raises(HTTPException) as blocked:
            service.delete_workflow(user, workflow_id)
        assert blocked.value.status_code == 409
    finally:
        manager.release(control)


def test_cancel_abandons_an_in_flight_call():
    async def _run():
        started = time.monotonic()
        token = cancel_check.set(lambda: time.monotonic() - started > 0.3)
        try:
            with pytest.raises(WorkflowCancelled):
                await run_cancellable(asyncio.sleep(30))
        finally:
            cancel_check.reset(token)
        assert time.monotonic() - started < 5

    asyncio.run(_run())


@pytest.mark.parametrize("reason", ["cancel", "timeout"])
def test_command_is_stopped(tmp_path, reason):
    started = time.monotonic()
    response = asyncio.run(
        WorkspaceCommandTool().execute(
            ToolRequest(
                tool_name="run_workspace_command",
                input={
                    "approved": True,
                    "workspace_root": str(tmp_path),
                    "command": f'"{sys.executable}" -c "import time; time.sleep(60)"',
                    "timeout_seconds": 5,
                },
                metadata={
                    "should_cancel": (lambda: time.monotonic() - started > 0.5)
                    if reason == "cancel"
                    else None
                },
            )
        )
    )
    assert response.success is False
    assert response.result["exit_code"] == -1
    assert response.result["timed_out"] is (reason == "timeout")
    assert time.monotonic() - started < 20


def test_api_returns_results_restored_from_a_checkpoint(env):
    service, user, workflow_id, root = env
    _await_approval(service, workflow_id, root)
    service.resume_workflow(user, workflow_id, approved=True, background=False)
    token = create_access_token({"sub": str(user.id), "email": user.email})

    with TestClient(create_app()) as client:
        response = client.get(
            f"/api/v1/workflows/{workflow_id}",
            headers={"Authorization": f"Bearer {token}"},
        )

    assert response.status_code == 200, response.text
    results = {r["agent_id"]: r for r in response.json()["agent_results"]}
    command_result = results["workspace_execution_tool"]
    assert command_result["status"] == "COMPLETED"
    assert "harness_marker" in command_result["result"]["stdout"]
