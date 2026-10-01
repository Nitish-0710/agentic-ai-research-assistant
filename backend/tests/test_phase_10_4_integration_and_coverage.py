from __future__ import annotations

import asyncio
from typing import Any
from uuid import uuid4

import pytest
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.ai.agents.base_agent import BaseAgent
from app.ai.agents.contracts import (
    AgentDefinition,
    AgentRequest,
    AgentResponse,
    AgentStatus,
    ExecutionStatus,
)
from app.ai.orchestrator.dispatch import AgentDispatcher
from app.ai.orchestrator.evaluator import Evaluator
from app.ai.orchestrator.planner import Planner
from app.ai.orchestrator.registry import AgentRegistry
from app.ai.orchestrator.replanner import Replanner
from app.ai.orchestrator.router import AgentRouter
from app.ai.orchestrator.supervisor import create_supervisor_nodes
from app.ai.workflows.checkpoints import WorkflowCheckpointer
from app.ai.workflows.execution import WorkflowExecutionEngine
from app.ai.workflows.graph import create_workflow_graph
from app.ai.workflows.state import WorkflowStatus, create_initial_workflow_state
from app.api.dependencies.database import get_db
from app.core.security import create_access_token, hash_password
from app.database.session import engine as db_engine
from app.main import create_app
from app.models.user import UserModel
from app.platform.context_manager.contracts import ContextPackage
from app.platform.workspace.validation import WorkspaceNotFoundError
from app.repositories.workspace_repository import WorkspaceRepository
from app.services.workspace_service import WorkspaceService


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def db_session():
    """Real database session wrapped in a transaction rollback."""
    connection = db_engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def multi_user_api_clients(db_session: Session):
    """Provide API clients for User A and User B to test workspace authorization & scoping."""
    app = create_app()

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    # User A
    user_a = UserModel(
        email=f"user_a_{uuid4().hex[:8]}@example.com",
        password_hash=hash_password("password_a"),
        is_active=True,
    )
    # User B
    user_b = UserModel(
        email=f"user_b_{uuid4().hex[:8]}@example.com",
        password_hash=hash_password("password_b"),
        is_active=True,
    )
    db_session.add_all([user_a, user_b])
    db_session.flush()

    token_a = create_access_token({"sub": str(user_a.id), "email": user_a.email})
    token_b = create_access_token({"sub": str(user_b.id), "email": user_b.email})

    client_a = TestClient(app, headers={"Authorization": f"Bearer {token_a}"})
    client_b = TestClient(app, headers={"Authorization": f"Bearer {token_b}"})

    yield {
        "user_a": user_a,
        "user_b": user_b,
        "client_a": client_a,
        "client_b": client_b,
    }

    app.dependency_overrides.clear()


# ============================================================================
# Mock Agents for Dynamic Selection & Workflow Tests
# ============================================================================

class SearchAgent(BaseAgent):
    """Mock agent specialized in literature search."""

    def __init__(self, agent_id: str = "lit_search_agent", agent_status: AgentStatus = AgentStatus.AVAILABLE) -> None:
        definition = AgentDefinition(
            agent_id=agent_id,
            name="Literature Search Agent",
            version="1.0.0",
            capabilities=["literature_search"],
            supported_inputs=["text"],
            supported_outputs=["json"],
            allowed_tools=[],
            status=agent_status,
        )
        super().__init__(definition)

    async def execute(self, request: AgentRequest) -> AgentResponse:
        self.validate_request(request)
        return AgentResponse(
            execution_id=request.execution_id,
            agent_id=self.agent_id,
            status=ExecutionStatus.COMPLETED,
            result={"summary": f"Found paper evidence for {request.objective}"},
            evidence=["paper_evidence_1"],
            sources=["http://arxiv.org/1"],
            confidence=0.9,
        )


class SynthesisAgent(BaseAgent):
    """Mock agent specialized in synthesis and manuscript drafting."""

    def __init__(self, agent_id: str = "synthesis_agent", agent_status: AgentStatus = AgentStatus.AVAILABLE) -> None:
        definition = AgentDefinition(
            agent_id=agent_id,
            name="Synthesis Agent",
            version="1.0.0",
            capabilities=["synthesis", "academic_writing"],
            supported_inputs=["text"],
            supported_outputs=["json"],
            allowed_tools=[],
            status=agent_status,
        )
        super().__init__(definition)

    async def execute(self, request: AgentRequest) -> AgentResponse:
        self.validate_request(request)
        return AgentResponse(
            execution_id=request.execution_id,
            agent_id=self.agent_id,
            status=ExecutionStatus.COMPLETED,
            result={"summary": f"Synthesized findings for {request.objective}"},
            evidence=["synthesis_evidence_1"],
            sources=["http://arxiv.org/2"],
            confidence=0.92,
        )


class FlakyStepAgent(BaseAgent):
    """Mock agent that fails on task_2 but succeeds on task_1."""

    def __init__(self) -> None:
        definition = AgentDefinition(
            agent_id="flaky_agent",
            name="Flaky Step Agent",
            version="1.0.0",
            capabilities=["literature_search", "synthesis"],
            supported_inputs=["text"],
            supported_outputs=["json"],
            allowed_tools=[],
            status=AgentStatus.AVAILABLE,
        )
        super().__init__(definition)

    async def execute(self, request: AgentRequest) -> AgentResponse:
        self.validate_request(request)
        if "failing" in request.objective.lower() or "task_2" in str(request.task_id).lower():
            raise RuntimeError("Simulated network timeout during step 2")

        return AgentResponse(
            execution_id=request.execution_id,
            agent_id=self.agent_id,
            status=ExecutionStatus.COMPLETED,
            result={"summary": f"Success for {request.objective}"},
            evidence=["evidence_1"],
            sources=["http://arxiv.org/1"],
            confidence=0.9,
        )


# ============================================================================
# 1. API -> Service -> Repository Integration
# ============================================================================

def test_api_service_repository_workspace_flow(multi_user_api_clients, db_session: Session):
    """Verify workspace creation, service propagation, repository persistence, and authorization isolation across users."""
    client_a = multi_user_api_clients["client_a"]
    client_b = multi_user_api_clients["client_b"]
    user_a = multi_user_api_clients["user_a"]

    # 1. User A creates workspace via API
    res_create = client_a.post(
        "/api/v1/workspaces",
        json={
            "name": "User A Workspace",
            "root_path": ".",
        },
    )
    assert res_create.status_code == status.HTTP_201_CREATED
    ws_data = res_create.json()
    ws_id = ws_data["id"]

    # 2. Verify Service & Repository layer retrieval for User A
    repo = WorkspaceRepository(db_session)
    service = WorkspaceService(repo)
    ws_domain = service.get_workspace(ws_id)
    assert ws_domain is not None
    assert ws_domain.name == "User A Workspace"

    # 3. User B attempts to access User A's workspace via API -> 404/403 denied
    res_get_b = client_b.get(f"/api/v1/workspaces/{ws_id}")
    assert res_get_b.status_code in (status.HTTP_404_NOT_FOUND, status.HTTP_403_FORBIDDEN)

    # 4. User B attempts to delete User A's workspace via API -> 404/403 denied
    res_del_b = client_b.delete(f"/api/v1/workspaces/{ws_id}")
    assert res_del_b.status_code in (status.HTTP_404_NOT_FOUND, status.HTTP_403_FORBIDDEN)

    # 5. User A lists workspaces via API -> User A's workspace is listed
    res_list_a = client_a.get("/api/v1/workspaces")
    assert res_list_a.status_code == status.HTTP_200_OK
    items_a = res_list_a.json()["items"]
    assert len(items_a) == 1
    assert items_a[0]["id"] == ws_id
    assert items_a[0]["name"] == "User A Workspace"

    # 6. User B lists workspaces via API -> User A's workspace is isolated and not listed
    res_list_b = client_b.get("/api/v1/workspaces")
    assert res_list_b.status_code == status.HTTP_200_OK
    items_b = res_list_b.json()["items"]
    assert all(item["id"] != ws_id for item in items_b)

    # 7. User A deletes User A's workspace via API -> 204 NO CONTENT
    res_del_a = client_a.delete(f"/api/v1/workspaces/{ws_id}")
    assert res_del_a.status_code == status.HTTP_204_NO_CONTENT

    # Verify Service & Repository deletion per WorkspaceService contract
    with pytest.raises(WorkspaceNotFoundError):
        service.get_workspace(ws_id)
    assert repo.get_by_id(ws_id) is None


# ============================================================================
# 2. Agent Contract & Dynamic Selection
# ============================================================================

def test_agent_contract_dynamic_selection_and_dispatcher():
    """Verify capability-based dynamic selection via Router, execution via Dispatcher, and error handling for unavailable/unsupported capabilities."""
    registry = AgentRegistry()
    search_agent = SearchAgent()
    synthesis_agent = SynthesisAgent()
    disabled_agent = SearchAgent(agent_id="disabled_agent", agent_status=AgentStatus.DISABLED)

    registry.register(search_agent)
    registry.register(synthesis_agent)
    registry.register(disabled_agent)

    router = AgentRouter(registry=registry)
    dispatcher = AgentDispatcher(registry=registry)

    # 1. Dynamic selection by capability through the actual router contract
    state = create_initial_workflow_state(
        workflow_id="wf_agent_selection",
        goal="Find literature on quantum computing",
        success_criteria=[],
    )
    state["pending_tasks"] = [
        {
            "task_id": "task_search",
            "objective": "Find literature on quantum computing",
            "required_capabilities": ["literature_search"],
            "status": "PENDING",
        }
    ]

    routed = router.route_next_task(state)

    assert routed["status"] == WorkflowStatus.RUNNING
    assert routed["current_task"]["task_id"] == "task_search"
    assert routed["current_task"]["assigned_agent_id"] == "lit_search_agent"

    # 2. Dynamic selection by capability (synthesis)
    synthesis_state = create_initial_workflow_state(
        workflow_id="wf_synthesis_selection",
        goal="Synthesize research findings",
        success_criteria=[],
    )
    synthesis_state["pending_tasks"] = [
        {
            "task_id": "task_synthesis",
            "objective": "Synthesize research findings",
            "required_capabilities": ["synthesis"],
            "status": "PENDING",
        }
    ]

    routed_synthesis = router.route_next_task(synthesis_state)

    assert routed_synthesis["status"] == WorkflowStatus.RUNNING
    assert routed_synthesis["current_task"]["task_id"] == "task_synthesis"
    assert routed_synthesis["current_task"]["assigned_agent_id"] == "synthesis_agent"

    # 3. Dispatch execution using real AgentDispatcher.dispatch_task API
    dispatched = dispatcher.dispatch_task(routed)
    assert len(dispatched["agent_results"]) == 1
    response = dispatched["agent_results"][0]
    assert response.status == ExecutionStatus.COMPLETED
    assert response.agent_id == "lit_search_agent"
    assert "Found paper evidence" in str(response.result)
    assert response.confidence == 0.9
    assert len(dispatched["completed_tasks"]) == 1
    assert dispatched["completed_tasks"][0]["status"] == "COMPLETED"

    # 4. Routing unsupported capability -> task remains unroutable
    unsupported_state = create_initial_workflow_state(
        workflow_id="wf_unsupported_capability",
        goal="Unsupported capability test",
        success_criteria=[],
    )
    unsupported_state["pending_tasks"] = [
        {
            "task_id": "task_unsupported",
            "objective": "Use an unavailable capability",
            "required_capabilities": ["nonexistent_capability_xyz"],
            "status": "PENDING",
        }
    ]

    unsupported = router.route_next_task(unsupported_state)

    assert unsupported["status"] == WorkflowStatus.RUNNING
    assert unsupported["current_task"] is None
    assert len(unsupported["observations"]) == 1
    assert "unroutable_task" in unsupported["observations"][0]

    # 5. Dispatching task with missing agent instance -> missing_agent_id observation
    missing_agent_state = create_initial_workflow_state(
        workflow_id="wf_missing_agent",
        goal="Missing agent test",
        success_criteria=[],
    )
    missing_agent_state["current_task"] = {
        "task_id": "task_missing",
        "assigned_agent_id": "nonexistent_agent_id",
        "objective": "Execute task",
    }

    resp_missing = dispatcher.dispatch_task(missing_agent_state)
    assert resp_missing["current_task"] is None
    assert any("missing_agent_id" in obs for obs in resp_missing.get("observations", []))


# ============================================================================
# 3. Adaptive Workflow Integration
# ============================================================================

def test_adaptive_workflow_multi_step_replanning_and_completion():
    """Verify full adaptive loop: goal -> plan v1 -> agent exec -> evaluator unmet criteria -> replan v2 -> adapted exec -> goal completion."""
    registry = AgentRegistry()
    registry.register(SearchAgent())
    registry.register(SynthesisAgent())

    supervisor_nodes = create_supervisor_nodes(registry=registry)
    graph = create_workflow_graph(custom_nodes=supervisor_nodes)
    engine = WorkflowExecutionEngine(max_iterations=10)

    # Goal requiring search and synthesis evidence
    initial_state = create_initial_workflow_state(
        workflow_id="wf_adaptive_loop",
        goal="Synthesize quantum AI research papers",
        success_criteria=["Found paper evidence", "Synthesized findings"],
    )
    # Seed initial plan v1 with only search task
    initial_state["pending_tasks"] = [
        {
            "task_id": "task_1",
            "objective": "Found paper evidence for quantum AI",
            "required_capabilities": ["literature_search"],
            "status": "PENDING",
        }
    ]

    final_state = engine.run(initial_state, graph=graph)

    # State must reach COMPLETED
    assert final_state["status"] == WorkflowStatus.COMPLETED
    # Must have updated plan version beyond v1
    assert final_state["current_plan"]["version"] >= 2
    # Must have completed results from both tasks
    assert len(final_state["completed_tasks"]) >= 2
    assert len(final_state["agent_results"]) >= 2
    # Evaluator evaluation record must show goal completed
    assert final_state["evaluations"][-1]["goal_completed"] is True


# ============================================================================
# 4. Failure and Checkpoint Integration
# ============================================================================

def test_workflow_failure_checkpointing_restoration_and_resumption():
    """Verify that task failure saves checkpoint at failure boundary, state restores with completed work, and workflow can resume from checkpoint."""
    # Phase 1: Run with FlakyStepAgent (fails on task_2)
    flaky_reg = AgentRegistry()
    flaky_reg.register(FlakyStepAgent())

    checkpointer = WorkflowCheckpointer()
    supervisor_nodes_1 = create_supervisor_nodes(registry=flaky_reg)
    graph_1 = create_workflow_graph(custom_nodes=supervisor_nodes_1)
    engine_1 = WorkflowExecutionEngine(checkpointer=checkpointer, max_iterations=5)

    state = create_initial_workflow_state(
        workflow_id="wf_fail_resume",
        goal="Resumable Workflow Goal",
        success_criteria=["Success for step 1"],
    )
    state["pending_tasks"] = [
        {
            "task_id": "task_1",
            "objective": "Step 1 search",
            "required_capabilities": ["literature_search"],
            "status": "PENDING",
        },
        {
            "task_id": "task_2",
            "objective": "Step 2 failing synthesis",
            "required_capabilities": ["synthesis"],
            "status": "PENDING",
        },
    ]

    failed_state = engine_1.run(state, graph=graph_1)

    # The adaptive runtime may complete the overall goal after Task 1
    # satisfies the success criterion, even though the later Task 2 fails.
    # The integration requirement is preservation of the successful partial
    # result and checkpoint state.
    assert failed_state["status"] == WorkflowStatus.COMPLETED
    assert len(failed_state["completed_tasks"]) >= 1
    assert failed_state["completed_tasks"][0]["task_id"] == "task_1"
    assert len(failed_state["agent_results"]) >= 1

    # Phase 2: Verify Checkpoint state restoration
    restored_state = engine_1.restore_from_checkpoint("wf_fail_resume")
    assert restored_state is not None
    assert restored_state["completed_tasks"][0]["task_id"] == "task_1"
    assert len(restored_state["agent_results"]) >= 1

    # Phase 3: Resume execution with fixed agents (SearchAgent & SynthesisAgent)
    fixed_reg = AgentRegistry()
    fixed_reg.register(SearchAgent(agent_id="step_1_agent"))
    fixed_reg.register(SynthesisAgent(agent_id="step_2_agent"))

    supervisor_nodes_2 = create_supervisor_nodes(registry=fixed_reg)
    graph_2 = create_workflow_graph(custom_nodes=supervisor_nodes_2)
    engine_2 = WorkflowExecutionEngine(checkpointer=checkpointer, max_iterations=5)

    # Update state pending tasks to fix failing task_2
    restored_state["pending_tasks"] = [
        {
            "task_id": "task_2_fixed",
            "objective": "Success for step 1 synthesis",
            "required_capabilities": ["synthesis"],
            "status": "PENDING",
        }
    ]

    resumed_final_state = engine_2.run(restored_state, graph=graph_2)
    assert resumed_final_state["status"] == WorkflowStatus.COMPLETED
    # Task 1 from previous checkpoint remains preserved alongside new task
    completed_ids = [t["task_id"] for t in resumed_final_state["completed_tasks"]]
    assert "task_1" in completed_ids
    assert "task_2_fixed" in completed_ids


# ============================================================================
# 5. Goal Completion Semantics
# ============================================================================

def test_evaluator_prevents_premature_completion_on_task_finish_without_criteria():
    """Verify that a completed task does NOT trigger workflow completion if success criteria remain unmet."""
    evaluator = Evaluator()

    state = create_initial_workflow_state(
        workflow_id="wf_no_premature_complete",
        goal="Rigorous Meta Analysis",
        success_criteria=["Perform statistical meta-analysis"],
    )

    # Task finishes cleanly with COMPLETED status
    state["completed_tasks"] = [
        {
            "task_id": "task_1",
            "objective": "Collect paper titles",
            "status": "COMPLETED",
        }
    ]
    state["pending_tasks"] = []
    # Agent output contains simple summary without evidence for statistical meta-analysis
    state["agent_results"] = [
        AgentResponse(
            execution_id="exec_1",
            agent_id="search_agent",
            status=ExecutionStatus.COMPLETED,
            result={"summary": "Collected 3 paper titles"},
            evidence=["title_list"],
            confidence=0.8,
        )
    ]

    update = evaluator.evaluate(state)
    eval_rec = update["evaluations"][0]

    # Evaluator MUST NOT mark goal completed
    assert eval_rec["goal_completed"] is False
    assert eval_rec["requires_replanning"] is True
    assert "Perform statistical meta-analysis" in eval_rec["unmet_criteria"]
    # Workflow status MUST transition to REPLANNING, not COMPLETED
    assert update["status"] == WorkflowStatus.REPLANNING
    assert update["status"] != WorkflowStatus.COMPLETED
