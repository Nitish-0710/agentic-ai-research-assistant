from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path
from typing import Any

from app.ai.tools.base import BaseTool
from app.ai.tools.contracts import ToolRequest, ToolResponse


class WorkspaceCommandTool(BaseTool):
    """Execute a shell command inside the authorized workspace ONLY after owner approval."""

    name = "run_workspace_command"
    description = (
        "Run a terminal command inside the workspace directory after explicit owner approval."
    )

    async def execute(self, request: ToolRequest) -> ToolResponse:
        if request.input.get("approved") is not True:
            return ToolResponse(
                tool_name=self.name,
                success=False,
                error="Owner approval is required before executing workspace commands.",
            )

        workspace_root = request.input.get("workspace_root") or request.metadata.get("workspace_root")
        command = str(request.input.get("command", "")).strip()
        if not workspace_root or not command:
            return ToolResponse(
                tool_name=self.name,
                success=False,
                error="workspace_root and command are required.",
            )

        cwd = Path(workspace_root).resolve()
        if not cwd.exists() or not cwd.is_dir():
            return ToolResponse(
                tool_name=self.name,
                success=False,
                error=f"Workspace directory '{cwd}' does not exist.",
            )

        timeout_seconds = min(180.0, max(5.0, float(request.input.get("timeout_seconds", 60.0))))

        def _run_sync() -> dict[str, Any]:
            try:
                completed = subprocess.run(
                    command,
                    cwd=str(cwd),
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=timeout_seconds,
                    encoding="utf-8",
                    errors="replace",
                )
                return {
                    "command": command,
                    "cwd": str(cwd),
                    "exit_code": completed.returncode,
                    "stdout": completed.stdout[-8000:],
                    "stderr": completed.stderr[-4000:],
                    "timed_out": False,
                }
            except subprocess.TimeoutExpired as exc:
                stdout = (exc.stdout or "")[-4000:] if isinstance(exc.stdout, str) else ""
                stderr = (exc.stderr or "")[-2000:] if isinstance(exc.stderr, str) else ""
                return {
                    "command": command,
                    "cwd": str(cwd),
                    "exit_code": -1,
                    "stdout": stdout,
                    "stderr": stderr + f"\nCommand timed out after {timeout_seconds}s.",
                    "timed_out": True,
                }

        result = await asyncio.to_thread(_run_sync)
        return ToolResponse(
            tool_name=self.name,
            success=not result["timed_out"] and result["exit_code"] == 0,
            result=result,
            error=None if result["exit_code"] == 0 else (result["stderr"] or f"Exit code {result['exit_code']}"),
        )
