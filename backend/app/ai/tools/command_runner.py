from __future__ import annotations

import asyncio
import os
import re
import signal
import subprocess
import tempfile
import time
from collections.abc import Callable
from pathlib import Path
from typing import IO, Any

from app.ai.tools.base import BaseTool
from app.ai.tools.contracts import ToolRequest, ToolResponse

# Programs a research project is run with. Anything else is refused, as are
# pipes, redirects and chaining, which would hide a second command.
ALLOWED_PROGRAMS = {"python", "python3", "py", "pytest", "node", "npm", "echo"}
_SHELL_OPERATORS = re.compile(r"[&|;<>`^\n]|\$\(")


def refusal_reason(command: str) -> str | None:
    """Why this command may not run even with approval, or None."""
    unquoted = re.sub(r'"[^"\n]*"', '""', command)
    if _SHELL_OPERATORS.search(unquoted):
        return "Pipes, redirects and chained commands are not allowed."
    quoted = re.match(r'\s*"([^"]+)"', command)
    program = quoted[1] if quoted else (command.split() or [""])[0]
    name = re.split(r"[\\/]", program)[-1].lower().removesuffix(".exe").removesuffix(".cmd")
    if name not in ALLOWED_PROGRAMS and not re.fullmatch(r"python\d(\.\d+)?", name):
        return (
            f"'{name}' is not an allowed program. Allowed: "
            + ", ".join(sorted(ALLOWED_PROGRAMS))
        )
    return None


STDOUT_LIMIT = 8000
STDERR_LIMIT = 4000


def _tail(stream: IO[bytes], limit: int) -> str:
    stream.seek(0)
    text = stream.read().decode("utf-8", errors="replace").replace("\r\n", "\n")
    if len(text) <= limit:
        return text
    return f"[earlier output truncated]\n{text[-limit:]}"


def _kill_tree(process: subprocess.Popen[bytes]) -> None:
    """Stop the shell and everything it started."""
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(process.pid)],
            capture_output=True,
            check=False,
        )
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    process.kill()
    process.wait()


def _run_command(
    command: str,
    cwd: Path,
    timeout_seconds: float,
    should_cancel: Callable[[], bool] | None,
) -> dict[str, Any]:
    # Output goes to files, so a chatty or orphaned child can never block a pipe.
    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        process = subprocess.Popen(
            command,
            cwd=str(cwd),
            shell=True,
            stdin=subprocess.DEVNULL,
            stdout=stdout,
            stderr=stderr,
            start_new_session=os.name != "nt",
        )
        deadline = time.monotonic() + timeout_seconds
        stopped_because = ""
        while process.poll() is None:
            if should_cancel is not None and should_cancel():
                stopped_because = "Command cancelled by the user."
            elif time.monotonic() > deadline:
                stopped_because = f"Command timed out after {timeout_seconds}s."
            if stopped_because:
                _kill_tree(process)
                break
            time.sleep(0.1)

        errors = _tail(stderr, STDERR_LIMIT)
        if stopped_because:
            errors = f"{errors}\n{stopped_because}"
        return {
            "command": command,
            "cwd": str(cwd),
            "exit_code": -1 if stopped_because else process.returncode,
            "stdout": _tail(stdout, STDOUT_LIMIT),
            "stderr": errors,
            "timed_out": stopped_because.startswith("Command timed out"),
        }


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

        workspace_root = request.input.get("workspace_root") or request.metadata.get(
            "workspace_root"
        )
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

        refused = refusal_reason(command)
        if refused:
            return ToolResponse(tool_name=self.name, success=False, error=refused)

        timeout_seconds = min(
            180.0, max(5.0, float(request.input.get("timeout_seconds", 60.0)))
        )
        result = await asyncio.to_thread(
            _run_command,
            command,
            cwd,
            timeout_seconds,
            request.metadata.get("should_cancel"),
        )
        succeeded = result["exit_code"] == 0
        return ToolResponse(
            tool_name=self.name,
            success=succeeded,
            result=result,
            error=None
            if succeeded
            else (result["stderr"].strip() or f"Exit code {result['exit_code']}"),
        )
