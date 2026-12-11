"""Follow-up changes to a draft: targeted, checked, and only applied on accept."""

from __future__ import annotations

import asyncio
from uuid import uuid4

import pytest
from app.ai.agents.contracts import AgentResponse, ExecutionStatus
from app.ai.evidence.ledger import build_ledger
from app.ai.orchestrator import registry as registry_module
from app.ai.revision import RevisionError, find_targets, revise, split_blocks, wants_new_papers
from app.ai.workflows.state import WorkflowStatus
from app.core.security import create_access_token
from app.database.session import SessionLocal
from app.main import create_app
from app.repositories.user_repository import UserRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.services.workflow_service import WorkflowService
from app.services.workspace_service import WorkspaceService
from fastapi.testclient import TestClient

BODY = """**Results**

The filter reached 91.5% accuracy [C1].

It counts words in each class.

**Limitations**

The data set is small.

In conclusion, the filter works on this data [C1]."""

RESULTS = [
    AgentResponse(
        "cmd",
        "workspace_execution_tool",
        ExecutionStatus.COMPLETED,
        {"command": "python run.py", "exit_code": 0, "stdout": "accuracy 91.5%"},
    )
]


class _LLM:
    provider = "scripted"

    def __init__(self, reply: str) -> None:
        self.reply = reply
        self.prompts: list[str] = []

    async def generate_text(self, prompt: str, **_) -> str:
        self.prompts.append(prompt)
        return self.reply


def _revise(instruction: str, reply: str = "Rewritten."):
    llm = _LLM(reply)
    result = asyncio.run(revise(llm, BODY, instruction, build_ledger(RESULTS)))
    return result, llm


@pytest.mark.parametrize(
    ("instruction", "expected"),
    [
        ("Shorten the second paragraph", [2]),
        ("Rewrite paragraph 1", [1]),
        ("Make the last paragraph stronger", [5]),
        ("Shorten the conclusion", [5]),
        ("Expand the limitations section", [3, 4, 5]),
        ("Remove the paragraph about counting words", []),
        ("Remove the paragraph about words", [2]),
    ],
)
def test_the_part_meant_is_found_by_code(instruction, expected):
    assert find_targets(instruction, split_blocks(BODY)) == expected


def test_removing_needs_no_model_and_leaves_the_rest_alone():
    result, llm = _revise("Remove the paragraph about words")
    assert llm.prompts == []
    assert result.body == BODY.replace("It counts words in each class.\n\n", "")
    assert result.before == "It counts words in each class."


def test_only_the_chosen_paragraph_is_rewritten():
    result, llm = _revise("Shorten the second paragraph", "Words are counted per class.")
    assert result.body == BODY.replace(
        "It counts words in each class.", "Words are counted per class."
    )
    assert "It counts words in each class." in llm.prompts[0]


def test_invented_figures_in_a_change_are_rejected():
    with pytest.raises(RevisionError, match="figures not found"):
        _revise("Shorten the second paragraph", "It is 99.9% better.")
    result, _ = _revise("Add a note on speed", "It runs fast. It is 40.5% faster.")
    assert "40.5" not in result.body
    assert result.body.index("It runs fast.") < result.body.index("In conclusion")


def test_unclear_requests_ask_for_the_part():
    with pytest.raises(RevisionError, match="which part"):
        _revise("Make it nicer", "I am not sure")


def test_requests_for_papers_are_recognised():
    assert wants_new_papers("Find two more papers and add them to related work")
    assert not wants_new_papers("Shorten the conclusion")


def test_change_is_proposed_then_accepted_through_the_api(tmp_path, monkeypatch):
    llm = _LLM("Words are counted per class.")
    real_registry = registry_module.get_default_agent_registry

    def scripted_registry():
        registry = real_registry()
        registry.get("writing_agent").llm_service = llm
        return registry

    monkeypatch.setattr(registry_module, "get_default_agent_registry", scripted_registry)

    session = SessionLocal()
    user = UserRepository(session).create(f"{uuid4().hex}@example.com", "hashed")
    workspaces = WorkspaceService(repository=WorkspaceRepository(session))
    workspace = workspaces.register_workspace(
        name="Rev", root_path=str(tmp_path), owner_id=user.id
    )
    service = WorkflowService(session=session, workspace_service=workspaces)
    wf = service.create_workflow(user, workspace.id, "Write a paper")["workflow_id"]
    state = service.persistence_service.restore_workflow_state(wf)
    draft = AgentResponse(
        "w1",
        "writing_agent",
        ExecutionStatus.COMPLETED,
        {"written_text": BODY, "body": BODY, "references": []},
    )
    state["agent_results"] = [*RESULTS, draft]
    state["status"] = WorkflowStatus.COMPLETED
    service.persistence_service.persist_checkpoint(wf, state)
    headers = {
        "Authorization": f"Bearer {create_access_token({'sub': str(user.id), 'email': user.email})}"
    }
    url = f"/api/v1/workflows/{wf}"

    with TestClient(create_app(), headers=headers) as client:
        ask = {"instruction": "Shorten the second paragraph"}
        proposed = client.post(f"{url}/revise", json=ask)
        assert proposed.status_code == 200, proposed.text
        assert proposed.json()["pending_revision"]["after"] == "Words are counted per class."
        assert len(proposed.json()["agent_results"]) == 2

        discarded = client.post(f"{url}/revision", json={"accept": False}).json()
        assert discarded["pending_revision"] is None
        assert len(discarded["agent_results"]) == 2

        client.post(f"{url}/revise", json=ask)
        accepted = client.post(f"{url}/revision", json={"accept": True}).json()
        newest = accepted["agent_results"][-1]["result"]
        assert "Words are counted per class." in newest["body"]
        assert newest["instruction"] == "Shorten the second paragraph"
        assert "## References\n[C1]" in newest["written_text"]

        assert client.post(f"{url}/revision", json={"accept": True}).status_code == 409
    session.close()
