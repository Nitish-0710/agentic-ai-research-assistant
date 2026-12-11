"""The ten specialised agents working on one paper, each on what came before."""

import json

from app.ai.agents.citation import CitationAgent
from app.ai.agents.conference import ConferenceAgent
from app.ai.agents.journal import JournalAgent
from app.ai.agents.literature_review import LiteratureReviewAgent
from app.ai.agents.outline import OutlineAgent
from app.ai.agents.paper_analysis import PaperAnalysisAgent
from app.ai.agents.research_gap import ResearchGapAgent
from app.ai.agents.reviewer import ReviewerAgent
from app.ai.agents.writing import WritingAgent
from app.ai.agents.contracts import AgentResponse, ExecutionStatus
from app.ai.orchestrator.dispatch import AgentDispatcher
from app.ai.orchestrator.planner import team_pipeline
from app.ai.orchestrator.registry import AgentRegistry
from app.ai.team.outline import from_text, to_text
from app.ai.tools.base import BaseTool
from app.ai.tools.contracts import ToolResponse
from app.ai.tools.registry import ToolRegistry
from app.ai.workflows.state import WorkflowStatus, create_initial_workflow_state

ABSTRACT = (
    "We study naive Bayes spam filters under data poisoning attacks. "
    "The filters lose accuracy when attackers inject crafted messages."
)
PAPER = {
    "title": "Poisoning Naive Bayes Spam Filters",
    "authors": ["David Miller", "Xin Hu"],
    "year": 2018,
    "venue": "arXiv",
    "url": "http://example.org/p1",
    "abstract": ABSTRACT,
}


class ScriptedModel:
    provider = "mock"

    async def generate_text(self, prompt: str, system_prompt: str = "", **_) -> str:
        if "three lines" in prompt:
            return (
                "Method: We study naive Bayes spam filters under data poisoning attacks\n"
                "Finding: The filters lose accuracy when attackers inject crafted messages\n"
                "Limitation: not stated"
            )
        if "Write ONE sentence" in prompt:
            return "Miller et al. (2018) cured cancer with 99 patients [P1]."
        if "research gaps" in prompt:
            return json.dumps(
                {"gaps": [{"gap": "Defences for small filters remain open", "sources": ["P1", "P9"]}]}
            )
        if "Plan a research paper" in prompt:
            return json.dumps({"title": "Poisoned Spam Filters", "sections": {}})
        if "strict peer reviewer" in prompt:
            return json.dumps(
                {"scores": {"clarity": 4}, "issues": [{"section": "Introduction", "problem": "Thin."}]}
            )
        return (
            "Here is the section:\nWe study naive Bayes spam filters under data "
            "poisoning attacks [P1]."
        )


class FoundVenues(BaseTool):
    name = "venue_search"
    description = "test"

    async def execute(self, request):
        venues = [
            {"name": "Journal of Filters", "type": "journal", "related_works": 7, "citedness": 3.0},
            {"name": "Filter Conference", "type": "conference", "related_works": 4},
        ]
        return ToolResponse(tool_name=self.name, result={"venues": venues, "source": "OpenAlex"})


def _run_team():
    model = ScriptedModel()
    tools = ToolRegistry()
    tools.register(FoundVenues())
    registry = AgentRegistry()
    for agent in (
        PaperAnalysisAgent, LiteratureReviewAgent, ResearchGapAgent, OutlineAgent,
        WritingAgent, CitationAgent, ReviewerAgent,
    ):
        registry.register(agent(llm_service=model))
    registry.register(ConferenceAgent(llm_service=model, tool_registry=tools))
    registry.register(JournalAgent(llm_service=model, tool_registry=tools))

    goal = "Write a survey paper on poisoning of spam filters"
    state = create_initial_workflow_state("w", goal)
    # the search agent talks to the network, so its result is supplied
    state["agent_results"] = [
        AgentResponse(
            execution_id="e0",
            agent_id="literature_search_agent",
            status=ExecutionStatus.COMPLETED,
            result={"query": "spam filter poisoning", "papers": [PAPER]},
        )
    ]
    dispatcher = AgentDispatcher(registry)
    paused = []
    for task in team_pipeline(goal, [])[1:]:
        agent = registry.find_candidates(task["required_capabilities"])[0]
        state["current_task"] = {**task, "assigned_agent_id": agent.agent_id}
        state["status"] = WorkflowStatus.RUNNING
        state.update(dispatcher.dispatch_task(state))
        if state["status"] == WorkflowStatus.WAITING_FOR_USER:
            paused.append(state["pending_approval"]["type"])
    return state, paused


def test_all_agents_complete_and_build_on_each_other():
    state, paused = _run_team()
    results = state["agent_results"]
    assert [r.agent_id for r in results if r.status != ExecutionStatus.COMPLETED] == []
    assert len({r.agent_id for r in results}) == 10
    assert paused == ["outline"]

    by_agent = {r.agent_id: r.result for r in results}
    # the invented sentence is replaced by the paper's own words
    review = by_agent["literature_review_agent"]["review"]
    assert "cancer" not in review
    assert '"The filters lose accuracy when attackers inject crafted messages"' in review
    assert "[P9]" not in by_agent["research_gap_agent"]["gaps"]
    paper = by_agent["writing_agent"]
    assert paper["sections"][:3] == ["Abstract", "Introduction", "Themes in the Literature"]
    assert "Here is the section" not in paper["body"]
    assert by_agent["citation_agent"]["reference_entries"][0].startswith("[1] David Miller")
    assert by_agent["reviewer_agent"]["issues"]
    assert by_agent["journal_agent"]["recommended_journals"] == ["Journal of Filters"]
    assert by_agent["conference_agent"]["recommended_conferences"] == ["Filter Conference"]


def test_the_owner_can_edit_the_outline_as_text():
    outline = from_text("# T\n## Introduction\n- a\n## Added\n- b", "x")
    assert [s["heading"] for s in outline["sections"]] == ["Introduction", "Added"]
    assert from_text(to_text(outline), "x") == outline


def test_a_draft_the_owner_edited_is_not_overwritten(tmp_path):
    from app.ai.export.service import save_draft
    from app.platform.workspace.file_access import ControlledFileAccess

    files = ControlledFileAccess(tmp_path)

    def results(text):
        return [{"agent_id": "writing_agent", "result": {"written_text": text}}]

    first = save_draft("a paper on X", results("one"), files)
    second = save_draft("a paper on X", results("two"), files, first)
    assert second["path"] == first["path"]
    assert files.read_text(second["path"]) == "two\n"

    files.write_text(second["path"], "my own words\n")
    third = save_draft("a paper on X", results("three"), files, second)
    assert third["path"] != second["path"]
    assert files.read_text(second["path"]) == "my own words\n"


def test_your_pdfs_become_sources_cited_by_page(tmp_path):
    import pymupdf

    from app.ai.evidence.ledger import build_ledger
    from app.ai.evidence.library import read_library
    from app.ai.evidence.verify import verify

    document = pymupdf.open()
    for text in ("Unrelated cover.", ABSTRACT + " " + "Spam filtering matters. " * 12):
        page = document.new_page()
        page.insert_textbox(page.rect + (36, 36, -36, -36), text)
    (tmp_path / "papers").mkdir()
    document.save(tmp_path / "papers" / "miller.pdf")

    pages = read_library(str(tmp_path), "naive Bayes spam filters poisoning")
    assert [(p["file"], p["page"]) for p in pages] == [("papers/miller.pdf", 2)]

    results = [{"agent_id": "literature_search_agent", "result": {"library": pages}}]
    ledger = build_ledger(results)
    assert ledger[0]["label"] == "papers/miller.pdf, p. 2"
    checked = verify("The filters cure cancer [D1].", ledger)
    assert "cancer" not in checked.text


def test_measured_values_become_a_table_and_a_chart(tmp_path):
    from docx import Document

    from app.ai.export import charts
    from app.ai.export.service import export_draft
    from app.platform.workspace.file_access import ControlledFileAccess

    output = "exit code 0\nloading data\naccuracy: 92.5% (37/40)\nrecall = 88%\nseed: 4"
    rows = charts.measurements([{"id": "C1", "text": output}])
    assert [(r["name"], r["value"]) for r in rows] == [
        ("accuracy", "92.5% (37/40)"),
        ("recall", "88%"),
    ]

    draft = {
        "written_text": "x",
        "title": "Measured",
        "body": "## Results\n\n" + charts.table(rows),
        "references": [{"id": "C1", "label": "output of `python eval.py`"}],
        "measurements": rows,
    }
    files = ControlledFileAccess(tmp_path)
    written = export_draft(
        "a paper", [{"agent_id": "writing_agent", "result": draft}], files
    )
    assert any(path.endswith("figure1.png") for path in written)
    assert "includegraphics" in files.read_text(written[0])
    document = Document(str(tmp_path / written[1]))
    assert document.inline_shapes and document.tables


def test_a_quick_question_is_answered_from_files(tmp_path):
    import asyncio

    from app.ai.quick import answer

    (tmp_path / "train.py").write_text("EPOCHS = 12\n", encoding="utf-8")
    (tmp_path / ".env").write_text("EPOCHS_KEY=sk-secret\n", encoding="utf-8")

    class Model:
        async def generate_text(self, prompt, system_prompt=""):
            assert "sk-secret" not in prompt
            return "It trains for 12 epochs [F1]. It also reaches 99% accuracy [F7]."

    found = asyncio.run(answer(Model(), str(tmp_path), "How many epochs?", []))
    assert "12 epochs [F1]" in found["answer"] and "99%" not in found["answer"]
    assert found["sources"] == ["[F1] train.py"]


def test_a_saved_api_key_is_never_sent_back(tmp_path, monkeypatch):
    from app.api.routes.models import ModelSettings, save_models
    from app.core import config

    monkeypatch.setattr(config, "APP_DATA_DIR", tmp_path)
    save_models(ModelSettings(provider="openai", api_key="sk-test-123"), None)
    # saving again with the field empty keeps the key
    status = save_models(ModelSettings(provider="openai", writer_model="m"), None)

    assert status.has_api_key and status.writer_model == "m"
    assert "sk-test-123" not in status.model_dump_json()
    assert "sk-test-123" in (tmp_path / "model_settings.json").read_text()


def test_the_checker_evaluation_holds_its_ground():
    """Guards the figure reported for the project; update both together."""
    import importlib.util
    from pathlib import Path

    folder = Path(__file__).resolve().parents[1] / "evaluation"
    spec = importlib.util.spec_from_file_location("checker_eval", folder / "run_checker_eval.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    found = module.evaluate(folder / "cases.json")
    assert (found["invented_stopped"], found["true_stopped"]) == (11, 2)


def test_the_sources_behind_a_run_can_be_read():
    from types import SimpleNamespace

    from app.api.routes.workflows import list_sources, router

    paper = {"title": "Spam filtering", "url": "https://example.org/p", "abstract": "Words."}
    results = [{"agent_id": "literature_search_agent", "result": {"papers": [paper]}}]
    service = SimpleNamespace(get_workflow=lambda user, wid: {"agent_results": results})

    [source] = list_sources("id", current_user=None, service=service)

    assert source["id"] == "P1" and source["url"] == "https://example.org/p"
    assert "Words." in source["text"]
    assert any(r.path.endswith("/{workflow_id}/sources") for r in router.routes)
