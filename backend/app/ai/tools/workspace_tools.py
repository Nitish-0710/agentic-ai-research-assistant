from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

from app.ai.evidence.secrets import is_secret_file
from app.ai.tools.base import BaseTool
from app.ai.tools.contracts import ToolRequest, ToolResponse
from app.platform.knowledge.discovery import DocumentDiscoveryService


BINARY_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".svg", ".bmp",
        ".pdf", ".docx", ".xlsx", ".pptx",
        ".exe", ".dll", ".so", ".dylib", ".bin", ".obj", ".o", ".a", ".lib",
        ".pyc", ".pyo", ".class", ".jar", ".wasm",
        ".zip", ".tar", ".gz", ".bz2", ".7z", ".rar",
        ".woff", ".woff2", ".ttf", ".otf", ".eot",
        ".db", ".sqlite", ".sqlite3", ".pkl", ".pt", ".onnx", ".safetensors",
        ".mp3", ".mp4", ".wav", ".avi", ".mov",
    }
)


def _resolve_safe_path(workspace_root: str | Path, relative_path: str = "") -> Path:
    """Resolve a path strictly inside workspace_root, raising ValueError on traversal."""
    root = Path(workspace_root).resolve()
    if not relative_path or relative_path.strip() in (".", "/", "\\"):
        return root
    cleaned = relative_path.strip().lstrip("/\\")
    target = (root / cleaned).resolve()
    if target != root and root not in target.parents:
        raise ValueError(f"Path '{relative_path}' escapes workspace root '{root}'")
    return target


def build_workspace_tree_summary(
    workspace_root: str | Path,
    max_entries: int = 120,
    max_depth: int = 4,
) -> str:
    """Build a concise directory tree overview of the workspace for agent context."""
    root = Path(workspace_root).resolve()
    if not root.exists() or not root.is_dir():
        return ""

    ignored = DocumentDiscoveryService.IGNORED_DIRS
    lines: list[str] = [f"{root.name}/"]
    count = 0

    def _walk(current: Path, prefix: str, depth: int) -> None:
        nonlocal count
        if depth > max_depth or count >= max_entries:
            return
        try:
            entries = sorted(
                current.iterdir(),
                key=lambda p: (not p.is_dir(), p.name.lower()),
            )
        except OSError:
            return

        visible = [e for e in entries if e.name not in ignored]
        for idx, entry in enumerate(visible):
            if count >= max_entries:
                lines.append(f"{prefix}... (truncated)")
                return
            is_last = idx == len(visible) - 1
            connector = "`-- " if is_last else "|-- "
            suffix = "/" if entry.is_dir() else ""
            lines.append(f"{prefix}{connector}{entry.name}{suffix}")
            count += 1
            if entry.is_dir():
                child_prefix = prefix + ("    " if is_last else "|   ")
                _walk(entry, child_prefix, depth + 1)

    _walk(root, "", 1)
    return "\n".join(lines)


class WorkspaceTreeTool(BaseTool):
    """List files and directories inside an authorized workspace."""

    name = "list_workspace_files"
    description = "List directory hierarchy and files inside the active workspace."

    async def execute(self, request: ToolRequest) -> ToolResponse:
        workspace_root = request.input.get("workspace_root") or request.metadata.get("workspace_root")
        if not workspace_root:
            return ToolResponse(
                tool_name=self.name,
                success=False,
                error="workspace_root is required.",
            )
        subpath = str(request.input.get("subpath", ""))
        max_entries = int(request.input.get("max_entries", 120))
        max_depth = int(request.input.get("max_depth", 4))
        try:
            target = _resolve_safe_path(workspace_root, subpath)
            if not target.exists():
                return ToolResponse(
                    tool_name=self.name,
                    success=False,
                    error=f"Path '{subpath}' does not exist in workspace.",
                )
            tree = build_workspace_tree_summary(
                target, max_entries=max_entries, max_depth=max_depth
            )
            return ToolResponse(
                tool_name=self.name,
                success=True,
                result={"tree": tree, "root": str(target)},
            )
        except Exception as exc:
            return ToolResponse(tool_name=self.name, success=False, error=str(exc))


class WorkspaceReadFileTool(BaseTool):
    """Read line ranges from a file inside the authorized workspace."""

    name = "read_workspace_file"
    description = "Read text/code lines from a file inside the active workspace."

    async def execute(self, request: ToolRequest) -> ToolResponse:
        workspace_root = request.input.get("workspace_root") or request.metadata.get("workspace_root")
        rel_path = str(request.input.get("path", "")).strip()
        if not workspace_root or not rel_path:
            return ToolResponse(
                tool_name=self.name,
                success=False,
                error="workspace_root and path are required.",
            )
        start_line = max(1, int(request.input.get("start_line", 1)))
        end_line = int(request.input.get("end_line", start_line + 149))
        if end_line - start_line > 249:
            end_line = start_line + 249

        try:
            target = _resolve_safe_path(workspace_root, rel_path)
            if is_secret_file(target):
                return ToolResponse(
                    tool_name=self.name,
                    success=False,
                    error=f"File '{rel_path}' may hold credentials and is not readable by agents.",
                )
            if not target.is_file():
                return ToolResponse(
                    tool_name=self.name,
                    success=False,
                    error=f"File '{rel_path}' not found in workspace.",
                )
            text = target.read_text(encoding="utf-8", errors="replace")
            all_lines = text.splitlines()
            total_lines = len(all_lines)
            slice_lines = all_lines[start_line - 1 : end_line]
            numbered = "\n".join(
                f"{idx}: {line}"
                for idx, line in enumerate(slice_lines, start=start_line)
            )
            return ToolResponse(
                tool_name=self.name,
                success=True,
                result={
                    "path": rel_path,
                    "start_line": start_line,
                    "end_line": min(end_line, total_lines),
                    "total_lines": total_lines,
                    "content": numbered,
                },
            )
        except Exception as exc:
            return ToolResponse(tool_name=self.name, success=False, error=str(exc))


class WorkspaceSearchCodeTool(BaseTool):
    """Search for text or regex patterns across source and document files in the workspace."""

    name = "search_workspace_code"
    description = "Search for symbols, functions, or text patterns across workspace files."

    async def execute(self, request: ToolRequest) -> ToolResponse:
        workspace_root = request.input.get("workspace_root") or request.metadata.get("workspace_root")
        query = str(request.input.get("query", "")).strip()
        if not workspace_root or not query:
            return ToolResponse(
                tool_name=self.name,
                success=False,
                error="workspace_root and query are required.",
            )
        max_matches = min(50, max(1, int(request.input.get("max_matches", 25))))
        ignored_dirs = DocumentDiscoveryService.IGNORED_DIRS
        ignored_files = DocumentDiscoveryService.IGNORED_FILES

        try:
            root = _resolve_safe_path(workspace_root)
            pattern = re.compile(query, re.IGNORECASE)
        except Exception as exc:
            return ToolResponse(tool_name=self.name, success=False, error=str(exc))

        matches: list[dict[str, Any]] = []
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in ignored_dirs]
            for fname in filenames:
                if fname in ignored_files or is_secret_file(fname):
                    continue
                fpath = Path(dirpath) / fname
                suffix = fpath.suffix.lower()
                if suffix in BINARY_EXTENSIONS:
                    continue
                try:
                    if fpath.stat().st_size > 512 * 1024:
                        continue
                    raw = fpath.read_bytes()
                    if b"\x00" in raw[:4096]:
                        continue
                    lines = raw.decode("utf-8", errors="replace").splitlines()
                except OSError:
                    continue
                rel = str(fpath.relative_to(root)).replace("\\", "/")
                for line_no, line in enumerate(lines, start=1):
                    if pattern.search(line):
                        matches.append(
                            {
                                "path": rel,
                                "line": line_no,
                                "text": line[:200],
                            }
                        )
                        if len(matches) >= max_matches:
                            return ToolResponse(
                                tool_name=self.name,
                                success=True,
                                result={"query": query, "matches": matches, "truncated": True},
                            )

        return ToolResponse(
            tool_name=self.name,
            success=True,
            result={"query": query, "matches": matches, "truncated": False},
        )
