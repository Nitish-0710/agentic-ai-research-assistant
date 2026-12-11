from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any

from app.ai.agents.base_agent import BaseAgent
from app.ai.agents.contracts import (
    AgentDefinition,
    AgentRequest,
    AgentResponse,
    ExecutionStatus,
)
from app.ai.tools.contracts import ToolRequest

logger = logging.getLogger(__name__)


def _script_to_run(objective: str, workspace_root: str) -> dict[str, str] | None:
    """The script the owner named and asked to run, so a model slip cannot skip it."""
    if not re.search(r"\b(run|execute)\b", objective, re.IGNORECASE):
        return None
    root = Path(workspace_root).resolve()
    for name in re.findall(r"[\w./-]+\.py\b", objective):
        script = (root / name).resolve()
        if script.is_file() and script.is_relative_to(root):
            return {
                "command": f"python {script.relative_to(root).as_posix()}",
                "reason": "You asked for this script to be run.",
            }
    return None


class CodebaseAnalysisAgent(BaseAgent):
    """Agent that inspects the workspace directory tree, reads source files, and optionally

    proposes owner-approved commands to gather verified empirical results.
    """

    def __init__(
        self,
        llm_service: Any | None = None,
        tool_registry: Any | None = None,
    ) -> None:
        definition = AgentDefinition(
            agent_id="codebase_analysis_agent",
            name="Codebase & Execution Agent",
            version="1.0.0",
            capabilities=["codebase_analysis", "experiment_execution"],
            supported_inputs=["objective", "workspace_root"],
            supported_outputs=["analysis", "files_read", "proposed_command"],
            allowed_tools=[
                "list_workspace_files",
                "read_workspace_file",
                "search_workspace_code",
            ],
        )
        super().__init__(
            definition=definition,
            llm_service=llm_service,
        )
        self.tool_registry = tool_registry

    async def execute(self, request: AgentRequest) -> AgentResponse:
        workspace_root = str(
            request.context.metadata.get("workspace_root")
            or request.input.get("workspace_root")
            or ""
        ).strip()

        if not workspace_root:
            return AgentResponse(
                execution_id=request.execution_id,
                agent_id=self.agent_id,
                status=ExecutionStatus.COMPLETED,
                result={
                    "analysis": "No local workspace directory is attached to this workflow.",
                    "files_read": [],
                },
            )

        tree_text = str(request.context.metadata.get("workspace_tree") or "")
        allowed = request.allowed_tools or self.definition.allowed_tools
        if not tree_text and self.tool_registry is not None:
            tree_resp = await self.tool_registry.execute_tool(
                ToolRequest(
                    tool_name="list_workspace_files",
                    agent_id=self.agent_id,
                    input={"workspace_root": workspace_root, "max_entries": 120, "max_depth": 4},
                ),
                allowed_tools=allowed,
            )
            if tree_resp.success:
                tree_text = str(tree_resp.result.get("tree", ""))

        files_to_read: list[str] = []
        proposed_cmd: dict[str, str] | None = None

        is_mock_llm = self.llm_service is None or getattr(
            self.llm_service, "provider", ""
        ) in {"mock", "stub", "fake", "test"}

        if not is_mock_llm and tree_text:
            plan_prompt = (
                "You are inspecting a local software/research workspace.\n"
                f"Objective: {request.objective}\n\n"
                f"Workspace directory tree:\n{tree_text[:4000]}\n\n"
                "Select up to 5 key files from the tree above to read so you understand the real codebase "
                "(e.g. entry points, core modules, README, config). "
                "Also, ONLY if the objective requires running tests, benchmarks, scripts, or CLI commands "
                "to obtain empirical results, propose 1 safe read/test command.\n"
                'Return ONLY JSON: {"files_to_read": ["path1", ...], "proposed_command": {"command": "...", "reason": "..."} | null}'
            )
            try:
                from app.ai.llm.service import extract_json_from_llm

                raw = await self.llm_service.generate_text(
                    prompt=plan_prompt,
                    system_prompt="Output valid JSON only.",
                )
                parsed = extract_json_from_llm(raw)
                if isinstance(parsed, dict):
                    raw_files = parsed.get("files_to_read", [])
                    if isinstance(raw_files, list):
                        files_to_read = [str(f).strip() for f in raw_files[:5] if str(f).strip()]
                    pc = parsed.get("proposed_command")
                    if isinstance(pc, dict) and str(pc.get("command", "")).strip():
                        proposed_cmd = {
                            "command": str(pc["command"]).strip(),
                            "reason": str(pc.get("reason", "Verify empirical results in workspace")).strip(),
                        }
            except Exception as exc:
                logger.warning("CodebaseAnalysisAgent planning failed: %s", exc)

        # a script the owner named wins: models drop it or get its path wrong
        proposed_cmd = _script_to_run(request.objective, workspace_root) or proposed_cmd
        if proposed_cmd:
            # the command already runs inside the folder, so "folder/x.py" would fail
            proposed_cmd["command"] = re.sub(
                rf"(?<=\s){re.escape(Path(workspace_root).name)}[\\/]",
                "",
                proposed_cmd["command"],
            )

        # models prefix paths with the folder's own name, which then match nothing
        prefix = f"{Path(workspace_root).name}/"
        files_to_read = [
            f.replace("\\", "/").removeprefix("./").removeprefix(prefix) for f in files_to_read
        ]
        files_to_read = [f for f in files_to_read if (Path(workspace_root) / f).is_file()]

        if not files_to_read:
            # Extract candidate file paths dynamically from the workspace tree
            for line in tree_text.splitlines():
                stripped = line.lstrip(" |`-")
                if stripped and not stripped.endswith("/") and "(truncated)" not in stripped:
                    files_to_read.append(stripped)
                if len(files_to_read) >= 5:
                    break
            if not files_to_read:
                files_to_read = ["README.md"]

        file_excerpts: list[dict[str, Any]] = []
        if self.tool_registry is not None:
            for rel_path in files_to_read:
                read_resp = await self.tool_registry.execute_tool(
                    ToolRequest(
                        tool_name="read_workspace_file",
                        agent_id=self.agent_id,
                        input={
                            "workspace_root": workspace_root,
                            "path": rel_path,
                            "start_line": 1,
                            "end_line": 120,
                        },
                    ),
                    allowed_tools=allowed,
                )
                if read_resp.success and read_resp.result.get("content"):
                    file_excerpts.append(
                        {
                            "path": rel_path,
                            "total_lines": read_resp.result.get("total_lines", 0),
                            "content": read_resp.result["content"],
                        }
                    )

        if is_mock_llm:
            analysis = (
                f"Inspected workspace tree ({len(tree_text.splitlines())} lines) and read "
                f"{len(file_excerpts)} files: {[f['path'] for f in file_excerpts]}."
            )
        else:
            excerpts_text = "\n\n".join(
                f"### File: {item['path']} ({item['total_lines']} lines)\n```\n{item['content'][:2500]}\n```"
                for item in file_excerpts
            )
            synth_prompt = (
                f"Objective: {request.objective}\n\n"
                f"Workspace Tree:\n{tree_text[:3000]}\n\n"
                f"Actual File Contents Read:\n{excerpts_text}\n\n"
                "Write a concise, strictly factual technical analysis of the codebase architecture, "
                "modules, and implementation details based ONLY on the tree and file contents above. "
                "Cite exact file paths and symbol names."
            )
            analysis = await self.llm_service.generate_text(
                prompt=synth_prompt,
                system_prompt="You are a rigorous software & research systems analyst. Never invent files or symbols not present in the context.",
            )

        result_payload: dict[str, Any] = {
            "analysis": analysis,
            "workspace_tree": tree_text,
            "files_read": [f["path"] for f in file_excerpts],
            "file_excerpts": file_excerpts,
        }

        already_resolved = bool(request.context.metadata.get("command_already_resolved"))
        if proposed_cmd and not already_resolved:
            result_payload["proposed_command"] = proposed_cmd["command"]
            result_payload["command_reason"] = proposed_cmd["reason"]
            result_payload["cwd"] = workspace_root
            result_payload["approval_reason"] = (
                f"Agent requests permission to run `{proposed_cmd['command']}` in `{workspace_root}`: "
                f"{proposed_cmd['reason']}"
            )

        return AgentResponse(
            execution_id=request.execution_id,
            agent_id=self.agent_id,
            status=ExecutionStatus.COMPLETED,
            result=result_payload,
        )
