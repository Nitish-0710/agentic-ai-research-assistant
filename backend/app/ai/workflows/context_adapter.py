from __future__ import annotations

from typing import Any

from app.ai.agents.contracts import AgentResponse
from app.ai.workflows.state import WorkflowState
from app.platform.context_manager.context_builder import ContextBuilder
from app.platform.context_manager.contracts import ContextPackage, ContextRequest


def transform_agent_responses_to_context_package(
    request: ContextRequest,
    agent_responses: list[Any],
    builder: ContextBuilder | None = None,
) -> ContextPackage:
    """Transform research agent responses into a generic Platform ContextPackage per TDD §27.

    AI-layer helper that maps domain-specific AgentResponse outputs into
    generic ContextPackage slices (workflow_results, sources, documents, metadata)
    without coupling the Platform Context Manager to AI-layer contracts.
    """
    context_builder = builder or ContextBuilder()

    workflow_results: list[dict[str, Any]] = []
    sources: list[dict[str, Any]] = []
    documents: list[dict[str, Any]] = []
    seen_sources: set[str] = set()

    for resp in agent_responses:
        if isinstance(resp, AgentResponse):
            # 1. Map agent response to generic workflow result
            res_entry: dict[str, Any] = {
                "agent_id": resp.agent_id,
                "execution_id": resp.execution_id,
                "status": str(resp.status),
                "result": resp.result,
                "confidence": resp.confidence,
                "warnings": list(resp.warnings),
                "error": resp.error,
            }
            workflow_results.append(res_entry)

            # 2. Extract and deduplicate source traceability records
            for src in resp.sources:
                if isinstance(src, dict):
                    src_key = (
                        src.get("paper_id")
                        or src.get("document_id")
                        or src.get("file_name")
                        or str(src)
                    )
                    if src_key not in seen_sources:
                        seen_sources.add(str(src_key))
                        sources.append(dict(src))

            # 3. Extract evidence items as generic document entries
            for ev in resp.evidence:
                if isinstance(ev, dict):
                    documents.append(dict(ev))
                elif hasattr(ev, "to_dict"):
                    documents.append(ev.to_dict())
                else:
                    documents.append(
                        {"content": str(ev), "source_agent": resp.agent_id}
                    )

        elif isinstance(resp, dict):
            res_entry = {
                "agent_id": resp.get("agent_id", "unknown_agent"),
                "execution_id": resp.get("execution_id"),
                "status": str(resp.get("status", "COMPLETED")),
                "result": resp.get("result"),
                "confidence": resp.get("confidence"),
                "warnings": list(resp.get("warnings", [])),
                "error": resp.get("error"),
            }
            workflow_results.append(res_entry)

            for src in resp.get("sources", []):
                if isinstance(src, dict):
                    src_key = (
                        src.get("paper_id")
                        or src.get("document_id")
                        or src.get("file_name")
                        or str(src)
                    )
                    if src_key not in seen_sources:
                        seen_sources.add(str(src_key))
                        sources.append(dict(src))

            for ev in resp.get("evidence", []):
                if isinstance(ev, dict):
                    documents.append(dict(ev))
                elif hasattr(ev, "to_dict"):
                    documents.append(ev.to_dict())
                else:
                    documents.append(
                        {
                            "content": str(ev),
                            "source_agent": resp.get("agent_id", "unknown_agent"),
                        }
                    )

    extra_metadata = {
        "research_agent_results_count": len(workflow_results),
        "source_count": len(sources),
        "document_count": len(documents),
    }

    return context_builder.build_package(
        request=request,
        documents=documents,
        workflow_results=workflow_results,
        sources=sources,
        extra_metadata=extra_metadata,
    )


def update_workflow_research_context(
    state: WorkflowState,
    builder: ContextBuilder | None = None,
) -> WorkflowState:
    """Update WorkflowState context with aggregated research context per TDD §31."""
    agent_results = list(state.get("agent_results", []))
    if not agent_results:
        return state

    ws_id = state.get("workspace_id")
    if not ws_id:
        raise ValueError(
            "workspace_id is required in WorkflowState for context aggregation"
        )
    goal = state.get("goal", "")

    req = ContextRequest(
        workspace_id=str(ws_id),
        task_id="research_context_aggregation",
        query=goal,
    )

    context_package = transform_agent_responses_to_context_package(
        request=req,
        agent_responses=agent_results,
        builder=builder,
    )

    # Preserve any existing documents/sources in state context if present
    existing_context = state.get("context")
    if isinstance(existing_context, ContextPackage):
        context_package.documents.extend(
            [
                d
                for d in existing_context.documents
                if d not in context_package.documents
            ]
        )
        context_package.sources.extend(
            [s for s in existing_context.sources if s not in context_package.sources]
        )
        context_package.memories.extend(
            [m for m in existing_context.memories if m not in context_package.memories]
        )
        context_package.conversation.extend(
            [
                c
                for c in existing_context.conversation
                if c not in context_package.conversation
            ]
        )
        context_package.metadata = {
            **existing_context.metadata,
            **context_package.metadata,
        }

    new_state = dict(state)
    new_state["context"] = context_package
    return WorkflowState(**new_state)  # type: ignore
