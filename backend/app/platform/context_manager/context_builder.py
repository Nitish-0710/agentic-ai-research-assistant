from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from app.platform.context_manager.contracts import ContextPackage, ContextRequest


class ContextBuilder:
    """Assembles raw heterogeneous context items into a structured ContextPackage

    with traceability metadata per TDD §27.4 and §27.5.
    """

    def build_package(
        self,
        request: ContextRequest,
        documents: list[Any] | None = None,
        memories: list[Any] | None = None,
        conversation: list[Any] | None = None,
        workflow_results: list[Any] | None = None,
        sources: list[Any] | None = None,
        extra_metadata: dict[str, Any] | None = None,
    ) -> ContextPackage:
        metadata: dict[str, Any] = {
            "workspace_id": request.workspace_id,
            "task_id": request.task_id,
            "query": request.query,
            "created_at": datetime.now(UTC).isoformat(),
        }
        if extra_metadata:
            metadata.update(extra_metadata)

        wf_res = list(workflow_results) if workflow_results is not None else []
        return ContextPackage(
            documents=list(documents) if documents is not None else [],
            memories=list(memories) if memories is not None else [],
            conversation=list(conversation) if conversation is not None else [],
            workflow_results=wf_res,
            sources=list(sources) if sources is not None else [],
            metadata=metadata,
        )
