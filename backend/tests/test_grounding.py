"""Evidence ledger, citation checks, secret handling and the paper pipeline."""

from __future__ import annotations

import asyncio

import pytest

from app.ai.agents.citation import CitationAgent
from app.ai.agents.contracts import AgentRequest, AgentResponse, ExecutionStatus
from app.ai.agents.literature_search import LiteratureSearchAgent
from app.ai.agents.writing import WritingAgent
from app.ai.agents.codebase_analysis import _script_to_run
from app.ai.evidence.ledger import build_ledger, select_for_prompt
from app.ai.evidence.secrets import redact
from app.ai.evidence.verify import verify
from app.ai.orchestrator.evaluator import Evaluator
from app.ai.orchestrator.planner import Planner
from app.ai.tools.contracts import ToolRequest
from app.ai.tools.workspace_tools import WorkspaceReadFileTool, WorkspaceSearchCodeTool
from app.ai.workflows.state import WorkflowStatus, create_initial_workflow_state
from app.platform.context_manager.contracts import ContextPackage


def _result(agent_id: str, **data) -> AgentResponse:
    return AgentResponse("e", agent_id, ExecutionStatus.COMPLETED, data)


RESULTS = [
    _result(
        "codebase_analysis_agent",
        file_excerpts=[{"path": "train.py", "content": "1: EPOCHS = 12"}],
    ),
    _result(
        "workspace_execution_tool",
        command="python train.py",
        exit_code=0,
        stdout="accuracy=0.9137 on 4000 samples",
    ),
    _result(
        "literature_search_agent",
        papers=[
            {"title": "Real Paper", "authors": ["A. Author"], "year": 2021, "doi": "10.1/x"}
        ],
    ),
]


class _ScriptedLLM:
    provider = "scripted"

    def __init__(self, *replies: str) -> None:
        self.replies = list(replies)
        self.prompts: list[str] = []

    async def generate_text(self, prompt: str, **_) -> str:
        self.prompts.append(prompt)
        return self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]


def _write(llm: _ScriptedLLM, results=RESULTS) -> AgentResponse:
    request = AgentRequest(
        workflow_id="w",
        task_id="t",
        execution_id="e",
        agent_id="writing_agent",
        objective="Write the results section",
        context=ContextPackage(metadata={"evidence": build_ledger(results)}),
    )
    return asyncio.run(WritingAgent(llm_service=llm).execute(request))


def test_ledger_records_files_commands_and_papers_with_stable_ids():
    ledger = build_ledger(RESULTS)
    assert [e["id"] for e in ledger] == ["F1", "C1", "P1"]
    assert "A. Author" in ledger[2]["label"] and "10.1/x" in ledger[2]["label"]
    assert build_ledger(RESULTS + RESULTS) == ledger


def test_writer_sees_command_output_and_file_contents():
    llm = _ScriptedLLM("Accuracy was 91.37% [C1] after 12 epochs [F1].")
    response = _write(llm)

    assert "accuracy=0.9137" in llm.prompts[0]
    assert "EPOCHS = 12" in llm.prompts[0]
    assert response.result["verification"]["removed_sentences"] == []
    assert "output of `python train.py`" in response.result["written_text"]
    assert len(llm.prompts) == 1


def test_invented_figures_and_citations_are_removed():
    llm = _ScriptedLLM(
        "Accuracy was 0.91 [C1]. It beat the baseline by 14.5% [C1]. "
        "Others agree [P9] [3] (Smith et al., 2020).\n\n"
        "## References\n[1] J. Fake, \"Invented\"."
    )
    response = _write(llm)
    text = response.result["written_text"]

    assert len(llm.prompts) == 2  # one chance to repair
    assert "0.91 [C1]" in text
    for invented in ("14.5", "[P9]", "[3]", "Smith", "J. Fake"):
        assert invented not in text.split("> **Check before use:**")[0]
    assert response.warnings


def test_figure_cited_to_the_wrong_evidence_is_flagged():
    checked = verify("There were 4000 samples [F1].", build_ledger(RESULTS))
    assert checked.uncited_figures == ["4000"]
    assert "4000" in checked.text


def test_writer_without_evidence_cites_nothing():
    response = _write(_ScriptedLLM("Models improve [P1]. They reach 99.9% accuracy."), results=[])
    assert "[P1]" not in response.result["written_text"]
    assert "99.9" not in response.result["written_text"]


def test_long_ledger_is_trimmed_to_the_prompt_budget():
    results = [
        _result("c", file_excerpts=[{"path": f"f{i}.py", "content": "x" * 5000}])
        for i in range(20)
    ]
    assert sum(len(e["text"]) for e in select_for_prompt(build_ledger(results))) <= 6000


def test_secrets_are_not_readable_and_are_redacted(tmp_path):
    (tmp_path / ".env").write_text("SECRET=hunter2", encoding="utf-8")
    (tmp_path / "app.py").write_text("SECRET = 'x'", encoding="utf-8")
    read = asyncio.run(
        WorkspaceReadFileTool().execute(
            ToolRequest(
                tool_name="read_workspace_file",
                input={"workspace_root": str(tmp_path), "path": ".env"},
            )
        )
    )
    found = asyncio.run(
        WorkspaceSearchCodeTool().execute(
            ToolRequest(
                tool_name="search_workspace_code",
                input={"workspace_root": str(tmp_path), "query": "SECRET"},
            )
        )
    )
    assert read.success is False
    assert [m["path"] for m in found.result["matches"]] == ["app.py"]
    assert "abcdefghijklmnop" not in redact('API_KEY="abcdefghijklmnop"')


def test_citation_agent_never_turns_the_objective_into_a_source():
    request = AgentRequest(
        workflow_id="w",
        task_id="t",
        execution_id="e",
        agent_id="citation_agent",
        objective="Verify citations for my paper",
    )
    response = asyncio.run(CitationAgent().execute(request))
    assert response.result["reference_entries"] == []
    assert response.warnings


def _steps(goal):
    return [t["required_capabilities"][0] for t in Planner().decompose_goal(goal)]


def test_one_section_is_written_with_a_short_pipeline():
    assert _steps("Write the results section for my project") == [
        "codebase_analysis",
        "literature_search",
        "academic_writing",
    ]


def test_a_full_paper_uses_all_ten_agents():
    steps = _steps("Write a research paper about my project")
    assert steps[0] == "codebase_analysis"
    assert len(set(steps[1:])) == 10
    survey = _steps("Write a survey paper on federated learning")
    assert survey == steps[1:]


def test_repeated_failure_ends_as_failed_not_completed():
    state = create_initial_workflow_state("w", "Prove it", ["unobtainable criterion"])
    state["agent_results"] = [RESULTS[0]]
    state["evaluations"] = [{}] * 4
    assert Evaluator().evaluate(state)["status"] == WorkflowStatus.FAILED


def test_search_query_is_a_topic_not_the_instruction():
    goal = "Write a survey paper on federated learning in hospitals"
    request = AgentRequest(
        workflow_id="w",
        task_id="t",
        execution_id="e",
        agent_id="literature_search_agent",
        objective=goal,
    )
    llm = _ScriptedLLM('"federated learning healthcare privacy"')
    agent = LiteratureSearchAgent(llm_service=llm)
    assert asyncio.run(agent._search_query(request, goal)) == (
        "federated learning healthcare privacy"
    )
    offline = LiteratureSearchAgent()
    assert asyncio.run(offline._search_query(request, goal)) == (
        "federated learning in hospitals"
    )


ABSTRACT = (
    "We study spam filtering with a naive Bayes classifier. "
    "Experiments on the Enron corpus show that word position features improve "
    "precision. Particle swarm optimization was not helpful for short messages."
)
PAPERS = [
    _result(
        "literature_search_agent",
        papers=[
            {"title": "Spam Filtering Study", "authors": ["T. Sun"], "year": 2009, "abstract": ABSTRACT},
            {"title": "Untold Methods", "authors": ["K. Agarwal"], "year": 2018},
        ],
    )
]


@pytest.mark.parametrize(
    "sentence",
    [
        "Sun found that the algorithm achieved high accuracy on a large dataset [P1].",
        "Our performance is consistent with previous studies [P1].",
        "Agarwal achieved high accuracy with particle swarms [P2].",
        "Particle swarm optimization was helpful for short messages [P1].",
        "Previous studies show that naive Bayes works well.",
        "Our results match the findings of other researchers.",
    ],
)
def test_claims_a_paper_does_not_make_are_removed(sentence):
    checked = verify(sentence, build_ledger(PAPERS))
    assert checked.text == ""
    assert checked.unsupported_claims == [sentence]
    assert checked.cited == []


@pytest.mark.parametrize(
    "sentence",
    [
        "Experiments on the Enron corpus show that word position features improve precision [P1].",
        "T. Sun reports that word position features improved precision on the Enron corpus [P1].",
    ],
)
def test_claims_a_paper_does_make_are_kept_with_their_passage(sentence):
    checked = verify(sentence, build_ledger(PAPERS))
    assert checked.text == sentence
    assert "word position features" in checked.support[0]["passage"]


def test_a_paper_without_an_abstract_can_still_be_named():
    sentence = 'Related work includes "Untold Methods" by Agarwal [P2].'
    checked = verify(sentence, build_ledger(PAPERS))
    assert checked.text == sentence and checked.support == []


def test_a_true_paraphrase_with_accents_and_several_sentences_is_kept():
    abstract = (
        "The results indicate that the algorithm achieved an accuracy of 90% before "
        "addressing class imbalance. After applying SMOTE, the final accuracy improved "
        "to 98%. These findings demonstrate that Naïve Bayes is an effective method "
        "for spam email classification."
    )
    paper = {"title": "Analisis Email Spam", "authors": ["Azan Rahman"], "abstract": abstract}
    ledger = build_ledger([_result("literature_search_agent", papers=[paper])])
    sentence = (
        "For example, a study by Azan Rahman [P1] found that a naive Bayes classifier "
        "achieved an accuracy of 98% in detecting spam emails after applying SMOTE to "
        "address class imbalance."
    )
    checked = verify(sentence, ledger)
    assert checked.text == sentence
    assert "98%" in checked.support[0]["passage"]


def test_a_number_in_source_code_is_not_a_measured_result():
    ledger = [{"id": "F1", "label": "run.py", "text": "print(100.0 * ok / total, 512)"}]
    checked = verify("Test accuracy was 100% [F1]. The buffer holds 512 items [F1].", ledger)
    assert checked.text == "The buffer holds 512 items [F1]."


def test_removed_citation_leaves_no_stray_space():
    checked = verify("The data is small [D9].", [])
    assert checked.text == "The data is small."


def test_a_named_script_is_proposed_even_if_the_model_forgets(tmp_path):
    (tmp_path / "classify.py").write_text("print(1)")
    root = str(tmp_path)
    assert _script_to_run("Run classify.py please", root)["command"] == "python classify.py"
    assert _script_to_run("Describe classify.py", root) is None
    assert _script_to_run("Run ../other.py", root) is None


def test_sentences_a_looping_model_repeats_are_kept_once():
    sentence = "The classifier counts how often each word appears in a class."
    checked = verify(f"{sentence} {sentence}\n\n{sentence}", [])
    assert checked.text.count(sentence) == 1
