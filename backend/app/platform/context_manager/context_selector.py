from __future__ import annotations

from app.platform.context_manager.contracts import ContextPackage


class ContextSelector:
    """Selects and filters context slices based on request criteria

    per TDD §27.3 and §27.6.
    """

    def select_context(
        self,
        package: ContextPackage,
        required_sources: list[str] | None = None,
        max_results: int = 20,
    ) -> ContextPackage:
        req_sources = set(required_sources) if required_sources else None

        docs = (
            package.documents
            if (req_sources is None or "documents" in req_sources)
            else []
        )
        mems = (
            package.memories
            if (req_sources is None or "memories" in req_sources)
            else []
        )
        conv = (
            package.conversation
            if (req_sources is None or "conversation" in req_sources)
            else []
        )
        wf_res = (
            package.workflow_results
            if (req_sources is None or "workflow_results" in req_sources)
            else []
        )
        srcs = (
            package.sources if (req_sources is None or "sources" in req_sources) else []
        )

        if max_results > 0:
            docs = docs[:max_results]
            mems = mems[:max_results]
            conv = conv[:max_results]
            wf_res = wf_res[:max_results]
            srcs = srcs[:max_results]

        return ContextPackage(
            documents=docs,
            memories=mems,
            conversation=conv,
            workflow_results=wf_res,
            sources=srcs,
            metadata=dict(package.metadata),
        )
