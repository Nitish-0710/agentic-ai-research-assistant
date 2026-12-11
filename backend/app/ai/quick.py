"""Answer a question from the project's files, without a research run."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

from app.ai.evidence.ledger import build_ledger, render, select_for_prompt
from app.ai.evidence.library import read_library
from app.ai.evidence.secrets import is_secret_file
from app.ai.evidence.verify import verify
from app.ai.export.service import EXPORT_DIR

MAX_FILES = 400
MAX_BYTES = 200_000
_TEXT = {
    ".py", ".md", ".txt", ".js", ".ts", ".tsx", ".jsx", ".java", ".c", ".cpp", ".h",
    ".rs", ".go", ".json", ".yaml", ".yml", ".toml", ".ini", ".csv", ".tex", ".sh",
}
_SKIP = {EXPORT_DIR, "node_modules", "__pycache__", "venv", "dist", "build", "target"}
_WORD = re.compile(r"[a-z0-9_]{3,}")
NOT_FOUND = "I could not find that in this project's files."


def relevant_files(root: str, question: str, limit: int = 5) -> list[dict[str, str]]:
    """The files that share the most words with the question; READMEs break ties."""
    wanted = set(_WORD.findall(question.lower()))
    scored: list[tuple[float, str, str]] = []
    seen = 0
    for folder, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = [d for d in dirs if d not in _SKIP and not d.startswith(".")]
        for name in sorted(names):
            path = Path(folder) / name
            if path.suffix.lower() not in _TEXT or is_secret_file(path):
                continue
            if path.is_symlink() or path.stat().st_size > MAX_BYTES:
                continue
            seen += 1
            if seen > MAX_FILES:
                break
            text = path.read_text(encoding="utf-8", errors="ignore")
            relative = path.relative_to(root).as_posix()
            found = set(_WORD.findall(text.lower()))
            score = len(wanted & found) + 3 * len(wanted & set(_WORD.findall(relative.lower())))
            if name.lower().startswith("readme"):
                score += 0.5
            if score:
                numbered = "\n".join(
                    f"{i}: {line}" for i, line in enumerate(text.splitlines()[:120], 1)
                )
                scored.append((score, relative, numbered))
    scored.sort(key=lambda s: (-s[0], s[1]))
    return [{"path": path, "content": content} for _, path, content in scored[:limit]]


async def answer(llm: Any, root: str, question: str, memory: list[str]) -> dict[str, Any]:
    results = [
        {
            "agent_id": "quick_question",
            "result": {
                "file_excerpts": relevant_files(root, question),
                "library": read_library(root, question, limit=4),
            },
        }
    ]
    shown = select_for_prompt(build_ledger(results), budget=7000)
    if not shown:
        return {"answer": NOT_FOUND, "sources": []}
    earlier = "\n".join(memory)[-1500:]
    reply = str(
        await llm.generate_text(
            prompt=(
                (f"Earlier in this project (background, not evidence):\n{earlier}\n\n" if earlier else "")
                + f"Evidence:\n{render(shown)}\n\nQuestion: {question}\n\n"
                "Answer briefly from the evidence only and cite it like [F1]. If it "
                f"is not there, reply exactly: {NOT_FOUND}"
            ),
            system_prompt="You answer questions about a project from its files.",
        )
    )
    # a quick answer is the model reading files, so claim wording is not matched
    checked = verify(reply, shown, question, check_claims=False)
    labels = {e["id"]: e["label"] for e in shown}
    return {
        "answer": checked.text or NOT_FOUND,
        "sources": [f"[{i}] {labels[i]}" for i in checked.cited if i in labels],
    }
