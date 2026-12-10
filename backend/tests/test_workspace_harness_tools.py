from __future__ import annotations

import asyncio

from app.ai.agents.codebase_analysis import CodebaseAnalysisAgent
from app.ai.agents.contracts import AgentRequest, ExecutionStatus
from app.ai.orchestrator.dispatch import AgentDispatcher
from app.ai.orchestrator.registry import AgentRegistry
from app.ai.tools.command_runner import WorkspaceCommandTool
from app.ai.tools.contracts import ToolRequest
from app.ai.tools.registry import ToolRegistry
from app.ai.tools.workspace_tools import (
    WorkspaceReadFileTool,
    WorkspaceSearchCodeTool,
    WorkspaceTreeTool,
)
from app.ai.workflows.state import WorkflowStatus, create_initial_workflow_state
from app.platform.context_manager.contracts import ContextPackage
from app.platform.knowledge.discovery import DocumentDiscoveryService
from app.platform.knowledge.domain import SupportedDocumentType
from app.platform.workspace.file_access import ControlledFileAccess


def test_workspace_tools_read_search_and_block_traversal(tmp_path):
    async def _run():
        (tmp_path / "src").mkdir()
        (tmp_path / "src" / "main.py").write_text(
            "def compute_metric(x):\n    return x * 2\n",
            encoding="utf-8",
        )
        (tmp_path / "node_modules").mkdir()
        (tmp_path / "node_modules" / "ignored.js").write_text("console.log('ignore')", encoding="utf-8")

        tree_resp = await WorkspaceTreeTool().execute(
            ToolRequest(tool_name="list_workspace_files", input={"workspace_root": str(tmp_path)})
        )
        assert tree_resp.success is True
        assert "main.py" in tree_resp.result["tree"]
        assert "node_modules" not in tree_resp.result["tree"]

        read_resp = await WorkspaceReadFileTool().execute(
            ToolRequest(
                tool_name="read_workspace_file",
                input={"workspace_root": str(tmp_path), "path": "src/main.py"},
            )
        )
        assert read_resp.success is True
        assert "def compute_metric" in read_resp.result["content"]

        traversal_resp = await WorkspaceReadFileTool().execute(
            ToolRequest(
                tool_name="read_workspace_file",
                input={"workspace_root": str(tmp_path), "path": "../secret.txt"},
            )
        )
        assert traversal_resp.success is False
        assert "escapes" in (traversal_resp.error or "")

        search_resp = await WorkspaceSearchCodeTool().execute(
            ToolRequest(
                tool_name="search_workspace_code",
                input={"workspace_root": str(tmp_path), "query": "compute_metric"},
            )
        )
        assert search_resp.success is True
        assert len(search_resp.result["matches"]) == 1
        assert search_resp.result["matches"][0]["path"] == "src/main.py"

    asyncio.run(_run())


def test_workspace_command_tool_requires_approval(tmp_path):
    async def _run():
        tool = WorkspaceCommandTool()

        denied = await tool.execute(
            ToolRequest(
                tool_name="run_workspace_command",
                input={"workspace_root": str(tmp_path), "command": "echo hello"},
            )
        )
        assert denied.success is False
        assert "approval" in (denied.error or "").lower()

        approved = await tool.execute(
            ToolRequest(
                tool_name="run_workspace_command",
                input={
                    "workspace_root": str(tmp_path),
                    "command": "echo harness_ok",
                    "approved": True,
                },
            )
        )
        assert approved.success is True
        assert approved.result["exit_code"] == 0
        assert "harness_ok" in approved.result["stdout"]

    asyncio.run(_run())


def test_discovery_indexes_source_code_and_skips_lockfiles(tmp_path):
    (tmp_path / "app.py").write_text("print('hi')", encoding="utf-8")
    (tmp_path / "package-lock.json").write_text("{}", encoding="utf-8")

    discovery = DocumentDiscoveryService()
    batch = discovery.discover_workspace_documents(ControlledFileAccess(tmp_path))
    rel_paths = [str(d.relative_path).replace("\\", "/") for d in batch.documents]

    assert "app.py" in rel_paths
    assert "package-lock.json" not in rel_paths
    py_doc = next(d for d in batch.documents if str(d.relative_path).endswith("app.py"))
    assert py_doc.document_type == SupportedDocumentType.CODE


def test_codebase_agent_reads_files_and_dispatcher_pauses_on_proposed_command(tmp_path):
    (tmp_path / "README.md").write_text("# Demo Project\nUses multi-agent RAG.", encoding="utf-8")

    class _FakeLLM:
        provider = "ollama"

        async def generate_text(self, prompt: str, system_prompt: str = "", **kwargs) -> str:
            if "files_to_read" in prompt:
                return (
                    '{"files_to_read": ["README.md"], '
                    '"proposed_command": {"command": "echo test_metric=99", "reason": "Verify benchmark"}}'
                )
            return "Architecture analysis grounded in README.md."

    tool_registry = ToolRegistry()
    tool_registry.register(WorkspaceTreeTool())
    tool_registry.register(WorkspaceReadFileTool())
    tool_registry.register(WorkspaceSearchCodeTool())

    agent = CodebaseAnalysisAgent(llm_service=_FakeLLM(), tool_registry=tool_registry)
    reg = AgentRegistry()
    reg.register(agent)
    dispatcher = AgentDispatcher(registry=reg)

    state = create_initial_workflow_state("wf-1", "Analyze this project and verify benchmark")
    state["context"] = ContextPackage(metadata={"workspace_root": str(tmp_path)})
    state["current_task"] = {
        "task_id": "task_1",
        "assigned_agent_id": "codebase_analysis_agent",
        "objective": "Analyze this project and verify benchmark",
    }

    next_state = dispatcher.dispatch_task(state)
    assert next_state["status"] == WorkflowStatus.WAITING_FOR_USER
    assert next_state["pending_approval"]["command"] == "echo test_metric=99"
    assert "README.md" in next_state["agent_results"][0].result["files_read"]
    assert next_state["agent_results"][0].status == ExecutionStatus.COMPLETED
