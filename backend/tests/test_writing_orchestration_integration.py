from __future__ import annotations

"""
Phase 6.4 — Writing/Synthesis Orchestration Integration Tests

Verifies that OutlineAgent and WritingAgent are correctly discoverable,
routable, and dispatchable through the existing orchestration infrastructure:

    Goal → Plan → Act → Observe → Evaluate → Satisfied/Replan → Continue

All tests use only the existing:
  - AgentRegistry / register_research_agents
  - AgentRouter
  - AgentDispatcher
  - Evaluator
  - Replanner
  - Supervisor / create_supervisor_nodes
  - WorkflowState / WorkflowStatus
  - ContextPackage (Phase 6.1)
  - transform_agent_responses_to_context_package
"""

import pytest
from app.ai.agents import (
    AgentResponse,
    ExecutionStatus,
    OutlineAgent,
    WritingAgent,
)
from app.ai.llm import MockLLMService
from app.ai.orchestrator import (
    AgentDispatcher,
    AgentRegistry,
    AgentRouter,
    Evaluator,
    Replanner,
    Supervisor,
    create_supervisor_nodes,
    register_research_agents,
)
from app.ai.workflows import (
    create_workflow_graph,
    transform_agent_responses_to_context_package,
)
from app.ai.workflows.state import WorkflowState, WorkflowStatus
from app.platform.context_manager.contracts import ContextPackage, ContextRequest


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def writing_orchestration_env():
    """Initialize registry, router, dispatcher, evaluator with all agents including
    OutlineAgent and WritingAgent."""
    llm = MockLLMService(default_response="Orchestrated writing output from LLM.")
    registry = AgentRegistry()
    register_research_agents(registry=registry, llm_service=llm)

    router = AgentRouter(registry=registry)
    dispatcher = AgentDispatcher(registry=registry)
    evaluator = Evaluator()
    replanner = Replanner()

    return {
        "llm": llm,
        "registry": registry,
        "router": router,
        "dispatcher": dispatcher,
        "evaluator": evaluator,
        "replanner": replanner,
    }


# ============================================================================
# 1. Registration: OutlineAgent and WritingAgent in the shared registry
# ============================================================================


def test_outline_and_writing_agents_registered(writing_orchestration_env):
    """Verify OutlineAgent and WritingAgent are present in the shared AgentRegistry
    after register_research_agents(), alongside Phase 5 research agents."""
    registry = writing_orchestration_env["registry"]
    agent_ids = [defn.agent_id for defn in registry.list_agents()]

    # Phase 5 agents still present
    assert "literature_search_agent" in agent_ids
    assert "paper_analysis_agent" in agent_ids
    assert "literature_review_agent" in agent_ids
    assert "research_gap_agent" in agent_ids

    # Phase 6.2 / 6.3 agents
    assert "outline_agent" in agent_ids
    assert "writing_agent" in agent_ids

    assert isinstance(registry.get("outline_agent"), OutlineAgent)
    assert isinstance(registry.get("writing_agent"), WritingAgent)


# ============================================================================
# 2. Capability-based routing: OutlineAgent and WritingAgent
# ============================================================================


def test_outline_agent_routed_by_outline_generation(writing_orchestration_env):
    """Verify AgentRouter selects outline_agent for 'outline_generation' capability."""
    router = writing_orchestration_env["router"]
    state: WorkflowState = {
        "workflow_id": "wf-route-outline",
        "status": WorkflowStatus.RUNNING,
        "pending_tasks": [
            {
                "task_id": "t-outline",
                "objective": "Generate paper outline",
                "required_capabilities": ["outline_generation"],
                "input": {"topic": "Quantum Computing"},
            }
        ],
        "current_task": None,
    }
    updated = router.route_next_task(state)
    assert updated["current_task"]["assigned_agent_id"] == "outline_agent"


def test_outline_agent_routed_by_paper_structuring(writing_orchestration_env):
    """Verify AgentRouter selects outline_agent for 'paper_structuring' capability."""
    router = writing_orchestration_env["router"]
    state: WorkflowState = {
        "workflow_id": "wf-route-structure",
        "status": WorkflowStatus.RUNNING,
        "pending_tasks": [
            {
                "task_id": "t-structure",
                "objective": "Structure paper sections",
                "required_capabilities": ["paper_structuring"],
                "input": {"topic": "AI Ethics"},
            }
        ],
        "current_task": None,
    }
    updated = router.route_next_task(state)
    assert updated["current_task"]["assigned_agent_id"] == "outline_agent"


def test_writing_agent_routed_by_academic_writing(writing_orchestration_env):
    """Verify AgentRouter selects writing_agent for 'academic_writing' capability."""
    router = writing_orchestration_env["router"]
    state: WorkflowState = {
        "workflow_id": "wf-route-writing",
        "status": WorkflowStatus.RUNNING,
        "pending_tasks": [
            {
                "task_id": "t-write",
                "objective": "Draft introduction section",
                "required_capabilities": ["academic_writing"],
                "input": {"topic": "NLP Advances", "section": "Introduction"},
            }
        ],
        "current_task": None,
    }
    updated = router.route_next_task(state)
    assert updated["current_task"]["assigned_agent_id"] == "writing_agent"


def test_writing_agent_routed_by_paper_drafting(writing_orchestration_env):
    """Verify AgentRouter selects writing_agent for 'paper_drafting' capability."""
    router = writing_orchestration_env["router"]
    state: WorkflowState = {
        "workflow_id": "wf-route-drafting",
        "status": WorkflowStatus.RUNNING,
        "pending_tasks": [
            {
                "task_id": "t-draft",
                "objective": "Draft full paper",
                "required_capabilities": ["paper_drafting"],
                "input": {"topic": "Federated Learning"},
            }
        ],
        "current_task": None,
    }
    updated = router.route_next_task(state)
    assert updated["current_task"]["assigned_agent_id"] == "writing_agent"


def test_writing_agent_routed_by_section_generation(writing_orchestration_env):
    """Verify AgentRouter selects writing_agent for 'section_generation' capability."""
    router = writing_orchestration_env["router"]
    state: WorkflowState = {
        "workflow_id": "wf-route-section",
        "status": WorkflowStatus.RUNNING,
        "pending_tasks": [
            {
                "task_id": "t-section",
                "objective": "Generate methodology section",
                "required_capabilities": ["section_generation"],
                "input": {"topic": "Transformer Models", "section": "Methodology"},
            }
        ],
        "current_task": None,
    }
    updated = router.route_next_task(state)
    assert updated["current_task"]["assigned_agent_id"] == "writing_agent"


# ============================================================================
# 3. Dispatch: OutlineAgent end-to-end through Router → Dispatcher
# ============================================================================


def test_dispatch_outline_agent(writing_orchestration_env):
    """Verify AgentDispatcher dispatches an outline_generation task to OutlineAgent
    and records the response in workflow state."""
    router = writing_orchestration_env["router"]
    dispatcher = writing_orchestration_env["dispatcher"]

    state: WorkflowState = {
        "workflow_id": "wf-dispatch-outline",
        "iteration": 1,
        "status": WorkflowStatus.RUNNING,
        "pending_tasks": [
            {
                "task_id": "task_outline_dispatch",
                "objective": "Generate outline for climate change AI paper",
                "required_capabilities": ["outline_generation"],
                "input": {"topic": "AI for Climate Change Modelling"},
            }
        ],
        "current_task": None,
        "completed_tasks": [],
        "agent_results": [],
    }

    state.update(router.route_next_task(state))
    assert state["current_task"]["assigned_agent_id"] == "outline_agent"

    state.update(dispatcher.dispatch_task(state))

    assert len(state["agent_results"]) == 1
    resp = state["agent_results"][0]
    assert isinstance(resp, AgentResponse)
    assert resp.agent_id == "outline_agent"
    assert resp.status == ExecutionStatus.COMPLETED
    assert "outline" in resp.result
    assert resp.result["topic"] == "AI for Climate Change Modelling"
    assert len(state["completed_tasks"]) == 1
    assert state["current_task"] is None


def test_dispatch_writing_agent(writing_orchestration_env):
    """Verify AgentDispatcher dispatches an academic_writing task to WritingAgent
    and records the response in workflow state."""
    router = writing_orchestration_env["router"]
    dispatcher = writing_orchestration_env["dispatcher"]

    state: WorkflowState = {
        "workflow_id": "wf-dispatch-writing",
        "iteration": 1,
        "status": WorkflowStatus.RUNNING,
        "pending_tasks": [
            {
                "task_id": "task_writing_dispatch",
                "objective": "Draft introduction for Federated Learning paper",
                "required_capabilities": ["academic_writing"],
                "input": {
                    "topic": "Federated Learning for Privacy-Preserving AI",
                    "section": "Introduction",
                },
            }
        ],
        "current_task": None,
        "completed_tasks": [],
        "agent_results": [],
    }

    state.update(router.route_next_task(state))
    assert state["current_task"]["assigned_agent_id"] == "writing_agent"

    state.update(dispatcher.dispatch_task(state))

    assert len(state["agent_results"]) == 1
    resp = state["agent_results"][0]
    assert isinstance(resp, AgentResponse)
    assert resp.agent_id == "writing_agent"
    assert resp.status == ExecutionStatus.COMPLETED
    assert "written_text" in resp.result
    assert resp.result["topic"] == "Federated Learning for Privacy-Preserving AI"
    assert resp.result["section"] == "Introduction"
    assert len(state["completed_tasks"]) == 1
    assert state["current_task"] is None


def test_dispatch_writing_agent_improve_mode(writing_orchestration_env):
    """Verify AgentDispatcher dispatches an 'improve' mode writing task to WritingAgent."""
    router = writing_orchestration_env["router"]
    dispatcher = writing_orchestration_env["dispatcher"]

    state: WorkflowState = {
        "workflow_id": "wf-dispatch-improve",
        "iteration": 1,
        "status": WorkflowStatus.RUNNING,
        "pending_tasks": [
            {
                "task_id": "task_improve_dispatch",
                "objective": "Improve abstract of drug discovery paper",
                "required_capabilities": ["academic_writing"],
                "input": {
                    "topic": "Graph Neural Networks for Drug Discovery",
                    "mode": "improve",
                    "draft": "GNNs help in finding drugs.",
                    "section": "Abstract",
                },
            }
        ],
        "current_task": None,
        "completed_tasks": [],
        "agent_results": [],
    }

    state.update(router.route_next_task(state))
    state.update(dispatcher.dispatch_task(state))

    resp = state["agent_results"][0]
    assert resp.agent_id == "writing_agent"
    assert resp.status == ExecutionStatus.COMPLETED
    assert resp.result["mode"] == "improve"


# ============================================================================
# 4. Context propagation: Phase 6.1 ContextPackage flows through dispatch
# ============================================================================


def test_outline_dispatch_with_phase61_context(writing_orchestration_env):
    """Verify OutlineAgent receives Phase 6.1 ContextPackage via dispatcher and uses it."""
    router = writing_orchestration_env["router"]
    dispatcher = writing_orchestration_env["dispatcher"]

    # Build Phase 6.1 context with research results
    review_resp = AgentResponse(
        execution_id="ex-review",
        agent_id="literature_review_agent",
        status=ExecutionStatus.COMPLETED,
        result={"review": "Comprehensive review of reinforcement learning methods."},
        sources=[{"paper_id": "p-rl-1", "title": "RL Survey"}],
    )
    ctx_pkg = transform_agent_responses_to_context_package(
        request=ContextRequest(workspace_id="ws-rl", query="RL Outline"),
        agent_responses=[review_resp],
    )

    state: WorkflowState = {
        "workflow_id": "wf-outline-ctx",
        "iteration": 1,
        "status": WorkflowStatus.RUNNING,
        "context": ctx_pkg,
        "pending_tasks": [
            {
                "task_id": "task_outline_ctx",
                "objective": "Generate outline for RL survey paper",
                "required_capabilities": ["outline_generation"],
                "input": {"topic": "Reinforcement Learning Survey"},
            }
        ],
        "current_task": None,
        "completed_tasks": [],
        "agent_results": [],
    }

    state.update(router.route_next_task(state))
    state.update(dispatcher.dispatch_task(state))

    resp = state["agent_results"][0]
    assert resp.agent_id == "outline_agent"
    assert resp.status == ExecutionStatus.COMPLETED
    # Context should have been consumed: context_summary_length > 0 since review was included
    assert resp.result["context_summary_length"] > 0
    # Sources from research context propagate through
    assert len(resp.sources) >= 1


def test_writing_dispatch_with_phase61_context(writing_orchestration_env):
    """Verify WritingAgent receives Phase 6.1 ContextPackage via dispatcher and uses it."""
    router = writing_orchestration_env["router"]
    dispatcher = writing_orchestration_env["dispatcher"]

    gap_resp = AgentResponse(
        execution_id="ex-gap",
        agent_id="research_gap_agent",
        status=ExecutionStatus.COMPLETED,
        result={"gap_analysis": "Gap: Insufficient privacy analysis in FL systems."},
        sources=[{"paper_id": "p-fl-1", "title": "FL Privacy Paper"}],
    )
    ctx_pkg = transform_agent_responses_to_context_package(
        request=ContextRequest(workspace_id="ws-fl", query="FL Writing Context"),
        agent_responses=[gap_resp],
    )

    state: WorkflowState = {
        "workflow_id": "wf-writing-ctx",
        "iteration": 1,
        "status": WorkflowStatus.RUNNING,
        "context": ctx_pkg,
        "pending_tasks": [
            {
                "task_id": "task_writing_ctx",
                "objective": "Draft methodology section for FL paper",
                "required_capabilities": ["academic_writing"],
                "input": {
                    "topic": "Federated Learning Privacy",
                    "section": "Methodology",
                },
            }
        ],
        "current_task": None,
        "completed_tasks": [],
        "agent_results": [],
    }

    state.update(router.route_next_task(state))
    state.update(dispatcher.dispatch_task(state))

    resp = state["agent_results"][0]
    assert resp.agent_id == "writing_agent"
    assert resp.status == ExecutionStatus.COMPLETED
    assert resp.result["context_used"] is True
    assert len(resp.sources) >= 1


# ============================================================================
# 5. Evaluator compatibility: OutlineAgent / WritingAgent results evaluated correctly
# ============================================================================


def test_evaluator_marks_completed_after_outline_task(writing_orchestration_env):
    """Verify Evaluator marks workflow COMPLETED after a successful outline task
    with no remaining pending tasks."""
    router = writing_orchestration_env["router"]
    dispatcher = writing_orchestration_env["dispatcher"]
    evaluator = writing_orchestration_env["evaluator"]

    state: WorkflowState = {
        "workflow_id": "wf-eval-outline",
        "goal": "Generate research paper outline",
        "iteration": 1,
        "status": WorkflowStatus.RUNNING,
        "pending_tasks": [
            {
                "task_id": "task_eval_outline",
                "objective": "Generate outline for AI Safety paper",
                "required_capabilities": ["outline_generation"],
                "input": {"topic": "AI Safety"},
            }
        ],
        "current_task": None,
        "completed_tasks": [],
        "agent_results": [],
        "evaluations": [],
        "observations": [],
    }

    state.update(router.route_next_task(state))
    state.update(dispatcher.dispatch_task(state))
    eval_update = evaluator.evaluate(state)
    state.update(eval_update)

    assert len(state["evaluations"]) == 1
    assert state["evaluations"][0]["goal_completed"] is True
    assert state["status"] == WorkflowStatus.COMPLETED


def test_evaluator_marks_completed_after_writing_task(writing_orchestration_env):
    """Verify Evaluator marks workflow COMPLETED after a successful writing task
    with no remaining pending tasks."""
    router = writing_orchestration_env["router"]
    dispatcher = writing_orchestration_env["dispatcher"]
    evaluator = writing_orchestration_env["evaluator"]

    state: WorkflowState = {
        "workflow_id": "wf-eval-writing",
        "goal": "Draft introduction section",
        "iteration": 1,
        "status": WorkflowStatus.RUNNING,
        "pending_tasks": [
            {
                "task_id": "task_eval_writing",
                "objective": "Draft introduction for BERT paper",
                "required_capabilities": ["academic_writing"],
                "input": {"topic": "BERT Language Model", "section": "Introduction"},
            }
        ],
        "current_task": None,
        "completed_tasks": [],
        "agent_results": [],
        "evaluations": [],
        "observations": [],
    }

    state.update(router.route_next_task(state))
    state.update(dispatcher.dispatch_task(state))
    eval_update = evaluator.evaluate(state)
    state.update(eval_update)

    assert len(state["evaluations"]) == 1
    assert state["evaluations"][0]["goal_completed"] is True
    assert state["status"] == WorkflowStatus.COMPLETED


# ============================================================================
# 6. Multi-task sequential: research → outline → writing in one workflow state
# ============================================================================


def test_sequential_research_outline_writing_tasks(writing_orchestration_env):
    """Verify the orchestrator can process research, outline, and writing tasks
    sequentially from a single pending_tasks queue — adaptive, not hard-coded."""
    router = writing_orchestration_env["router"]
    dispatcher = writing_orchestration_env["dispatcher"]
    evaluator = writing_orchestration_env["evaluator"]

    state: WorkflowState = {
        "workflow_id": "wf-multi-task",
        "goal": "Produce a complete research paper draft",
        "iteration": 1,
        "status": WorkflowStatus.RUNNING,
        "pending_tasks": [
            {
                "task_id": "t1",
                "objective": "Review literature on transformers",
                "required_capabilities": ["literature_review"],
                "input": {"materials_text": "Attention Is All You Need; BERT; GPT-3."},
            },
            {
                "task_id": "t2",
                "objective": "Generate paper outline",
                "required_capabilities": ["outline_generation"],
                "input": {"topic": "Transformer Architectures Survey"},
            },
            {
                "task_id": "t3",
                "objective": "Draft introduction section",
                "required_capabilities": ["academic_writing"],
                "input": {
                    "topic": "Transformer Architectures Survey",
                    "section": "Introduction",
                },
            },
        ],
        "current_task": None,
        "completed_tasks": [],
        "agent_results": [],
        "evaluations": [],
        "observations": [],
    }

    # Process all three tasks through route → dispatch cycles
    for _ in range(3):
        state.update(router.route_next_task(state))
        state.update(dispatcher.dispatch_task(state))

    assert len(state["completed_tasks"]) == 3
    assert len(state["agent_results"]) == 3
    assert state["current_task"] is None

    agent_ids = [r.agent_id for r in state["agent_results"]]
    assert "literature_review_agent" in agent_ids
    assert "outline_agent" in agent_ids
    assert "writing_agent" in agent_ids

    # All tasks should have COMPLETED status
    for resp in state["agent_results"]:
        assert resp.status == ExecutionStatus.COMPLETED

    # Final evaluation should mark workflow as complete
    state.update(evaluator.evaluate(state))
    assert state["evaluations"][-1]["goal_completed"] is True


# ============================================================================
# 7. Replanner: unroutable writing task triggers replanning
# ============================================================================


def test_replanner_handles_unroutable_writing_task(writing_orchestration_env):
    """Verify Evaluator triggers REPLANNING and Replanner preserves the unroutable
    writing task in pending_tasks for further routing attempts."""
    router = writing_orchestration_env["router"]
    evaluator = writing_orchestration_env["evaluator"]
    replanner = writing_orchestration_env["replanner"]

    # Task with an unknown capability to simulate unroutable scenario
    state: WorkflowState = {
        "workflow_id": "wf-replan-writing",
        "goal": "Generate citation-formatted paper",
        "iteration": 1,
        "status": WorkflowStatus.RUNNING,
        "pending_tasks": [
            {
                "task_id": "t-unknown",
                "objective": "Format citations in APA style",
                "required_capabilities": ["citation_formatting"],  # not registered
                "input": {"topic": "Citation Test"},
            }
        ],
        "current_task": None,
        "completed_tasks": [],
        "agent_results": [],
        "evaluations": [],
        "observations": [],
    }

    # Router cannot match → records unroutable observation
    state.update(router.route_next_task(state))
    assert state["current_task"] is None
    assert any("unroutable_task" in obs for obs in state.get("observations", []))

    # Evaluator sees unroutable → triggers REPLANNING
    state.update(evaluator.evaluate(state))
    assert state["status"] == WorkflowStatus.REPLANNING

    # Replanner updates plan version and keeps adapted task in pending
    state.update(replanner.replan(state))
    assert state["status"] == WorkflowStatus.RUNNING
    assert len(state["pending_tasks"]) >= 1


# ============================================================================
# 8. Supervisor integration: node handlers include writing agents
# ============================================================================


def test_supervisor_node_handlers_support_writing_agents(writing_orchestration_env):
    """Verify Supervisor node handlers route and dispatch writing tasks correctly."""
    registry = writing_orchestration_env["registry"]
    supervisor = Supervisor(registry=registry)

    state: WorkflowState = {
        "workflow_id": "wf-supervisor-write",
        "iteration": 1,
        "status": WorkflowStatus.RUNNING,
        "pending_tasks": [
            {
                "task_id": "sup_task_write",
                "objective": "Draft conclusion for AI paper",
                "required_capabilities": ["academic_writing"],
                "input": {"topic": "AI in Education", "section": "Conclusion"},
            }
        ],
        "current_task": None,
        "completed_tasks": [],
        "agent_results": [],
        "evaluations": [],
        "observations": [],
    }

    # Route via supervisor router_node
    state.update(supervisor.router_node(state))
    assert state["current_task"]["assigned_agent_id"] == "writing_agent"

    # Dispatch via supervisor agent_execution_node
    state.update(supervisor.agent_execution_node(state))

    assert len(state["agent_results"]) == 1
    resp = state["agent_results"][0]
    assert resp.agent_id == "writing_agent"
    assert resp.status == ExecutionStatus.COMPLETED

    # Evaluate via supervisor evaluator_node
    state.update(supervisor.evaluator_node(state))
    assert state["evaluations"][-1]["goal_completed"] is True


def test_supervisor_node_handlers_support_outline_agent(writing_orchestration_env):
    """Verify Supervisor node handlers route and dispatch outline tasks correctly."""
    registry = writing_orchestration_env["registry"]
    supervisor = Supervisor(registry=registry)

    state: WorkflowState = {
        "workflow_id": "wf-supervisor-outline",
        "iteration": 1,
        "status": WorkflowStatus.RUNNING,
        "pending_tasks": [
            {
                "task_id": "sup_task_outline",
                "objective": "Generate outline for genomics paper",
                "required_capabilities": ["paper_structuring"],
                "input": {"topic": "Genomics and Machine Learning"},
            }
        ],
        "current_task": None,
        "completed_tasks": [],
        "agent_results": [],
        "evaluations": [],
        "observations": [],
    }

    state.update(supervisor.router_node(state))
    assert state["current_task"]["assigned_agent_id"] == "outline_agent"

    state.update(supervisor.agent_execution_node(state))

    resp = state["agent_results"][0]
    assert resp.agent_id == "outline_agent"
    assert resp.status == ExecutionStatus.COMPLETED
    assert "outline" in resp.result

    state.update(supervisor.evaluator_node(state))
    assert state["evaluations"][-1]["goal_completed"] is True


# ============================================================================
# 9. LangGraph workflow graph: writing tasks execute end-to-end
# ============================================================================


def test_workflow_graph_executes_writing_task_end_to_end(writing_orchestration_env):
    """Verify the full LangGraph workflow (create_workflow_graph + Supervisor nodes)
    executes an academic_writing task from start to COMPLETED status."""
    registry = writing_orchestration_env["registry"]
    supervisor = Supervisor(registry=registry)

    graph = create_workflow_graph(custom_nodes=supervisor.get_node_handlers())

    initial_state: WorkflowState = {
        "workflow_id": "wf-graph-writing",
        "goal": "Draft abstract for transfer learning paper",
        "success_criteria": [],
        "iteration": 1,
        "status": WorkflowStatus.PENDING,
        "pending_tasks": [
            {
                "task_id": "graph_task_write",
                "objective": "Draft abstract for transfer learning paper",
                "required_capabilities": ["academic_writing"],
                "input": {
                    "topic": "Transfer Learning in Computer Vision",
                    "section": "Abstract",
                },
            }
        ],
        "current_task": None,
        "completed_tasks": [],
        "agent_results": [],
        "evaluations": [],
        "observations": [],
        "current_plan": {"goal": "Draft abstract for transfer learning paper"},
    }

    result = graph.invoke(initial_state)

    assert result["status"] == WorkflowStatus.COMPLETED
    assert len(result["agent_results"]) == 1
    resp = result["agent_results"][0]
    assert resp.agent_id == "writing_agent"
    assert resp.status == ExecutionStatus.COMPLETED
    assert "written_text" in resp.result


def test_workflow_graph_executes_outline_task_end_to_end(writing_orchestration_env):
    """Verify the full LangGraph workflow executes an outline_generation task
    from start to COMPLETED status."""
    registry = writing_orchestration_env["registry"]
    supervisor = Supervisor(registry=registry)

    graph = create_workflow_graph(custom_nodes=supervisor.get_node_handlers())

    initial_state: WorkflowState = {
        "workflow_id": "wf-graph-outline",
        "goal": "Generate outline for NLP survey paper",
        "success_criteria": [],
        "iteration": 1,
        "status": WorkflowStatus.PENDING,
        "pending_tasks": [
            {
                "task_id": "graph_task_outline",
                "objective": "Generate outline for NLP survey paper",
                "required_capabilities": ["outline_generation"],
                "input": {"topic": "Natural Language Processing Survey"},
            }
        ],
        "current_task": None,
        "completed_tasks": [],
        "agent_results": [],
        "evaluations": [],
        "observations": [],
        "current_plan": {"goal": "Generate outline for NLP survey paper"},
    }

    result = graph.invoke(initial_state)

    assert result["status"] == WorkflowStatus.COMPLETED
    assert len(result["agent_results"]) == 1
    resp = result["agent_results"][0]
    assert resp.agent_id == "outline_agent"
    assert resp.status == ExecutionStatus.COMPLETED
    assert "outline" in resp.result
