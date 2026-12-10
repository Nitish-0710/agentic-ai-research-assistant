from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from app.ai.llm.contracts import LLMRequest
from app.ai.llm.service import OllamaLLMService, get_llm_service
from app.ai.tools.academic_search import (
    ArxivSearchProvider,
    CompositeAcademicSearchProvider,
    CrossRefSearchProvider,
    MockAcademicSearchProvider,
    OpenAlexSearchProvider,
)
from app.ai.workflows.execution import WorkflowExecutionEngine
from app.ai.workflows.runtime_manager import WorkflowRuntimeManager
from app.ai.workflows.state import WorkflowStatus, create_initial_workflow_state
from app.database.base import Base
from app.platform.workspace.workspace_service import WorkspaceService
from app.repositories.user_repository import UserRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.services.workflow_service import WorkflowService
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool


def test_get_llm_service_ollama_factory() -> None:
    svc = get_llm_service(provider="ollama", model_name="llama3.1:8b")
    assert isinstance(svc, OllamaLLMService)
    assert svc.model_name == "llama3.1:8b"
    assert svc.provider == "ollama"


def test_ollama_llm_service_generate_with_mock_http() -> None:
    svc = OllamaLLMService(model_name="qwen3.5:4b")
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json.return_value = {
        "message": {"content": "Synthesized academic summary."},
        "prompt_eval_count": 42,
        "eval_count": 18,
        "done_reason": "stop",
    }

    mock_client = AsyncMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.post = AsyncMock(return_value=mock_resp)

    with patch("httpx.AsyncClient", return_value=mock_client):
        res = asyncio.run(svc.generate(LLMRequest(prompt="Summarize FL")))

    assert res.content == "Synthesized academic summary."
    assert res.usage["total_tokens"] == 60


def test_academic_search_providers_and_composite_fallback() -> None:
    # OpenAlex reconstruct_abstract
    abstract = OpenAlexSearchProvider._reconstruct_abstract(
        {"Federated": [0], "learning": [1], "works": [2]}
    )
    assert abstract == "Federated learning works"

    # Arxiv XML parsing with mocked client
    arxiv_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom">
      <entry>
        <id>http://arxiv.org/abs/2401.00001</id>
        <title>Federated Healthcare Survey</title>
        <summary>Survey abstract.</summary>
        <published>2024-01-10T00:00:00Z</published>
        <author><name>Jane Doe</name></author>
      </entry>
    </feed>"""
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.raise_for_status = MagicMock()
    mock_resp.text = arxiv_xml
    mock_http = AsyncMock()
    mock_http.get = AsyncMock(return_value=mock_resp)

    arxiv = ArxivSearchProvider(http_client=mock_http)
    arxiv_res = asyncio.run(arxiv.search("federated learning", limit=5))
    assert len(arxiv_res.papers) == 1
    assert arxiv_res.papers[0].title == "Federated Healthcare Survey"
    assert arxiv_res.papers[0].year == 2024

    # Composite falls back to MockAcademicSearchProvider when live providers fail
    failing_http = AsyncMock()
    failing_http.get = AsyncMock(side_effect=RuntimeError("offline"))
    comp = CompositeAcademicSearchProvider(
        providers=[
            OpenAlexSearchProvider(http_client=failing_http),
            CrossRefSearchProvider(http_client=failing_http),
        ],
        fallback_provider=MockAcademicSearchProvider(),
    )
    comp_res = asyncio.run(comp.search("federated learning", limit=2))
    assert len(comp_res.papers) == 1


def test_execution_engine_budgets_pause_cancel_and_events() -> None:
    events: list[str] = []
    engine = WorkflowExecutionEngine(max_iterations=5, max_total_tokens=50)
    state = create_initial_workflow_state(workflow_id="wf-budget", goal="Test")
    state["total_tokens_used"] = 100  # Exceeds budget immediately

    out = engine.run(
        state,
        on_event=lambda ev, _data: events.append(ev),
    )
    assert out["status"] == WorkflowStatus.FAILED
    assert "budget_exceeded" in events

    # Pause signal
    state_pause = create_initial_workflow_state(workflow_id="wf-pause", goal="Test")
    paused_out = engine.run(state_pause, should_pause=lambda: True)
    assert paused_out["status"] == WorkflowStatus.PAUSED

    # Cancel signal
    state_cancel = create_initial_workflow_state(workflow_id="wf-cancel", goal="Test")
    cancelled_out = engine.run(state_cancel, should_cancel=lambda: True)
    assert cancelled_out["status"] == WorkflowStatus.CANCELLED


def test_workflow_service_pause_resume_cancel_and_sse(tmp_path: Path) -> None:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    session: Session = SessionLocal()
    try:
        user = UserRepository(session).create("hitl@example.com", "hashed")
        ws_dir = tmp_path / "ws"
        ws_dir.mkdir()
        ws = WorkspaceRepository(session).create(
            type("DTO", (), {"name": "WS", "root_path": str(ws_dir), "status": "READY"})(),
            owner_id=user.id,
        )
        ws_svc = WorkspaceService(repository=WorkspaceRepository(session))
        wf_svc = WorkflowService(session=session, workspace_service=ws_svc)

        created = wf_svc.create_workflow(user, ws.id, "Test HITL lifecycle")
        wf_id = created["workflow_id"]

        paused = wf_svc.pause_workflow(user, wf_id)
        assert paused["status"] == WorkflowStatus.PAUSED

        resumed = wf_svc.resume_workflow(
            user, wf_id, approved=True, user_input="Looks good", background=False
        )
        assert resumed["status"] == WorkflowStatus.COMPLETED
        assert {"user_feedback": "Looks good"} in resumed["observations"]

        cancelled = wf_svc.cancel_workflow(user, wf_id)
        assert cancelled["status"] == WorkflowStatus.CANCELLED

        # Verify SSE streaming from runtime manager
        mgr = WorkflowRuntimeManager()
        mgr.emit("sse-test", "iteration_completed", {"iteration": 1})
        mgr.emit("sse-test", "workflow_finished", {"status": "COMPLETED"})

        async def _collect() -> list[str]:
            out: list[str] = []
            async for chunk in mgr.stream_events("sse-test", poll_interval=0.01):
                out.append(chunk)
            return out

        streamed = asyncio.run(_collect())
        assert len(streamed) == 2
        assert "event: iteration_completed" in streamed[0]
        assert json.loads(streamed[1].split("data: ")[1])["status"] == "COMPLETED"
    finally:
        session.close()
