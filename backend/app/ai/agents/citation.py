from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from app.ai.agents.base_agent import BaseAgent
from app.ai.agents.contracts import (
    AgentDefinition,
    AgentRequest,
    AgentResponse,
    ExecutionStatus,
)
from app.ai.llm.service import get_llm_service

if TYPE_CHECKING:
    from app.ai.llm.service import LLMService

logger = logging.getLogger(__name__)

SUPPORTED_STYLES = {"IEEE", "APA", "ACM", "MLA", "CHICAGO"}


def validate_source_metadata(source: dict[str, Any]) -> dict[str, Any]:
    """Validate bibliographic metadata of a source and report missing fields/deficiencies.

    Per Citation Agent behavior rule: Identify incomplete metadata without fabricating.
    """
    missing_fields: list[str] = []
    deficiencies: list[str] = []

    # Check authors
    authors = source.get("authors") or source.get("author")
    if not authors:
        missing_fields.append("authors")
        deficiencies.append("Missing author attribution.")

    # Check title
    title = source.get("title")
    if not title:
        missing_fields.append("title")
        deficiencies.append("Missing publication title.")

    # Check publication year
    year = source.get("year") or source.get("publication_year") or source.get("date")
    if not year:
        missing_fields.append("year")
        deficiencies.append("Missing publication year.")

    # Check publication venue
    venue = (
        source.get("venue")
        or source.get("journal")
        or source.get("publisher")
        or source.get("booktitle")
    )
    if not venue:
        missing_fields.append("venue")
        deficiencies.append("Missing publication venue, journal, or publisher.")

    # Check persistent identifier (DOI or URL)
    doi = source.get("doi")
    url = source.get("url")
    if not doi and not url:
        missing_fields.append("doi_or_url")
        deficiencies.append("Missing persistent identifier (DOI or URL).")

    is_complete = len([f for f in missing_fields if f != "doi_or_url"]) == 0

    return {
        "title": title or "[Untitled]",
        "is_complete": is_complete,
        "missing_fields": missing_fields,
        "deficiencies": deficiencies,
    }


def format_source_reference(
    source: dict[str, Any],
    style: str = "IEEE",
    index: int = 1,
) -> dict[str, str]:
    """Format a single source into an in-text citation and reference entry

    for IEEE, APA, ACM, MLA, or Chicago styles without fabricating missing information.
    """
    style_upper = (style or "IEEE").upper().strip()
    if style_upper not in SUPPORTED_STYLES:
        style_upper = "IEEE"

    authors_raw = source.get("authors") or source.get("author")
    if isinstance(authors_raw, list):
        authors_list = [str(a).strip() for a in authors_raw if str(a).strip()]
    elif isinstance(authors_raw, str) and authors_raw.strip():
        authors_list = [authors_raw.strip()]
    else:
        authors_list = []

    title = str(source.get("title") or "[Untitled]").strip()
    year = str(
        source.get("year")
        or source.get("publication_year")
        or source.get("date")
        or "n.d."
    ).strip()
    venue = str(
        source.get("venue")
        or source.get("journal")
        or source.get("publisher")
        or source.get("booktitle")
        or ""
    ).strip()
    volume = str(source.get("volume") or "").strip()
    issue = str(source.get("issue") or source.get("number") or "").strip()
    pages = str(source.get("pages") or "").strip()
    doi = str(source.get("doi") or "").strip()
    url = str(source.get("url") or "").strip()

    if authors_list:
        first_author = authors_list[0]
        if " et al" in first_author.lower() or " et. al" in first_author.lower():
            first_author_last = first_author
        else:
            first_author_last = first_author.split()[-1]
    else:
        first_author_last = "[Unknown Author]"

    if style_upper == "IEEE":
        in_text = f"[{index}]"
        author_fmt = ", ".join(authors_list) if authors_list else "[Unknown Author]"
        ref = f"[{index}] {author_fmt}, \"{title},\""
        if venue:
            ref += f" {venue},"
        if volume:
            ref += f" vol. {volume},"
        if issue:
            ref += f" no. {issue},"
        if pages:
            ref += f" pp. {pages},"
        ref += f" {year}."
        if doi:
            ref += f" DOI: {doi}."
        elif url:
            ref += f" Available: {url}."

    elif style_upper == "APA":
        if not authors_list:
            author_fmt = "[Unknown Author]"
            in_text = f"([Unknown Author], {year})"
        elif " et al" in authors_list[0].lower() or " et. al" in authors_list[0].lower():
            author_fmt = authors_list[0]
            in_text = f"({authors_list[0]}, {year})"
        elif len(authors_list) == 1:
            author_fmt = authors_list[0]
            in_text = f"({first_author_last}, {year})"
        elif len(authors_list) == 2:
            author_fmt = f"{authors_list[0]} & {authors_list[1]}"
            second_last = (
                authors_list[1]
                if (" et al" in authors_list[1].lower() or " et. al" in authors_list[1].lower())
                else authors_list[1].split()[-1]
            )
            in_text = f"({first_author_last} & {second_last}, {year})"
        else:
            author_fmt = f"{authors_list[0]} et al."
            in_text = f"({first_author_last} et al., {year})"

        ref = f"{author_fmt} ({year}). {title}."
        if venue:
            ref += f" {venue}."
        if volume:
            ref += f" {volume}" + (f"({issue})" if issue else "") + "."
        if pages:
            ref += f" pp. {pages}."
        if doi:
            ref += f" https://doi.org/{doi}"
        elif url:
            ref += f" {url}"

    elif style_upper == "ACM":
        in_text = f"[{index}]"
        author_fmt = ", ".join(authors_list) if authors_list else "[Unknown Author]"
        ref = f"[{index}] {author_fmt}. {year}. {title}."
        if venue:
            ref += f" In {venue}."
        if volume or issue:
            ref += f" {volume}" + (f", {issue}" if issue else "") + "."
        if pages:
            ref += f" {pages}."
        if doi:
            ref += f" DOI:https://doi.org/{doi}"

    elif style_upper == "MLA":
        if not authors_list:
            author_fmt = "[Unknown Author]"
            in_text = f"(\"{title[:20]}...\")"
        elif " et al" in authors_list[0].lower() or " et. al" in authors_list[0].lower():
            author_fmt = authors_list[0]
            in_text = f"({authors_list[0]})"
        else:
            author_fmt = authors_list[0]
            if len(authors_list) > 1:
                author_fmt += ", et al."
            in_text = f"({first_author_last})"

        ref = f"{author_fmt} \"{title}.\""
        if venue:
            ref += f" {venue},"
        if volume:
            ref += f" vol. {volume},"
        if issue:
            ref += f" no. {issue},"
        ref += f" {year}"
        if pages:
            ref += f", pp. {pages}"
        ref += "."

    elif style_upper == "CHICAGO":
        if not authors_list:
            author_fmt = "[Unknown Author]"
            in_text = f"(\"{title[:20]}...\", {year})"
        elif " et al" in authors_list[0].lower() or " et. al" in authors_list[0].lower():
            author_fmt = authors_list[0]
            in_text = f"({authors_list[0]} {year})"
        else:
            author_fmt = authors_list[0]
            if len(authors_list) > 1:
                author_fmt += " et al."
            in_text = f"({first_author_last} {year})"

        ref = f"{author_fmt}. \"{title}.\""
        if venue:
            ref += f" {venue}"
        if volume:
            ref += f" {volume}"
        if issue:
            ref += f", no. {issue}"
        ref += f" ({year})"
        if pages:
            ref += f": {pages}"
        ref += "."
        if doi:
            ref += f" https://doi.org/{doi}."

    else:
        in_text = f"[{index}]"
        author_fmt = ", ".join(authors_list) if authors_list else "[Unknown Author]"
        ref = f"[{index}] {author_fmt}, \"{title},\" {venue}, {year}."

    return {
        "in_text": in_text,
        "reference": ref,
        "style": style_upper,
    }


class CitationAgent(BaseAgent):
    """Specialized agent for generating and formatting academic citations and references per TDD/AAS.

    Supports IEEE, APA, ACM, MLA, and Chicago citation styles.
    Validates metadata completeness and identifies deficiencies without fabricating missing information.
    Does NOT orchestrate other agents.
    """

    def __init__(
        self,
        definition: AgentDefinition | None = None,
        llm_service: LLMService | None = None,
    ) -> None:
        def_to_use = definition or AgentDefinition(
            agent_id="citation_agent",
            name="Citation Agent",
            version="1.0.0",
            capabilities=[
                "citation_generation",
                "reference_formatting",
                "citation_validation",
            ],
            supported_inputs=[
                "paper_metadata",
                "doi",
                "author_info",
                "citation_style",
                "sources",
            ],
            supported_outputs=[
                "in_text_citation",
                "reference_entry",
                "formatted_citation",
                "validation_result",
            ],
            allowed_tools=[],
        )
        super().__init__(definition=def_to_use, llm_service=llm_service)

    def _extract_sources(self, request: AgentRequest) -> list[dict[str, Any]]:
        """Extract source dictionaries from request input or attached ContextPackage."""
        sources: list[dict[str, Any]] = []

        # 1. Inspect request.input
        input_sources = request.input.get("sources")
        if isinstance(input_sources, list):
            for s in input_sources:
                if isinstance(s, dict):
                    sources.append(s)
                elif isinstance(s, str) and s.strip():
                    sources.append({"title": s.strip()})
        elif isinstance(request.input.get("source"), dict):
            sources.append(request.input["source"])
        elif isinstance(request.input.get("paper_metadata"), dict):
            sources.append(request.input["paper_metadata"])

        # Single metadata fields provided directly in request.input
        if not sources and (request.input.get("title") or request.input.get("doi")):
            src: dict[str, Any] = {}
            for k in [
                "title",
                "authors",
                "author",
                "year",
                "date",
                "publication_year",
                "venue",
                "journal",
                "publisher",
                "booktitle",
                "volume",
                "issue",
                "number",
                "pages",
                "doi",
                "url",
            ]:
                if k in request.input:
                    src[k] = request.input[k]
            if src:
                sources.append(src)

        # 2. Inspect request.context (Phase 4-6 ContextPackage)
        if not sources and request.context:
            if request.context.sources:
                for s in request.context.sources:
                    if isinstance(s, dict):
                        title_val = str(s.get("title") or "").strip()
                        if title_val and title_val not in {"[Untitled]", "[Untitled Document]"}:
                            sources.append(s)
                    elif isinstance(s, str) and s.strip():
                        sources.append({"title": s.strip()})
            if not sources and request.context.documents:
                for doc in request.context.documents:
                    if isinstance(doc, dict):
                        title_val = str(doc.get("title") or "").strip()
                        if not title_val:
                            continue
                        sources.append(
                            {
                                "title": title_val,
                                "authors": doc.get("authors") or doc.get("author") or [],
                                "year": doc.get("year") or doc.get("date"),
                                "venue": doc.get("venue") or doc.get("journal"),
                                "doi": doc.get("doi"),
                                "url": doc.get("url"),
                            }
                        )

        return sources

    async def execute(self, request: AgentRequest) -> AgentResponse:
        """Execute citation generation, formatting, and metadata validation."""
        self.validate_request(request)

        style_raw = (
            request.input.get("style")
            or request.input.get("citation_style")
            or "IEEE"
        )
        style = str(style_raw).strip().upper()
        if style not in SUPPORTED_STYLES:
            style = "IEEE"

        sources = self._extract_sources(request)

        # If no sources found but objective is provided, treat objective as target topic/source
        if not sources:
            objective_str = str(request.objective or "").strip()
            if not objective_str and not request.input:
                return AgentResponse(
                    execution_id=request.execution_id,
                    agent_id=self.agent_id,
                    status=ExecutionStatus.FAILED,
                    error="CitationAgent requires paper metadata, sources, or document context to format citations.",
                )
            if objective_str:
                sources.append({"title": objective_str})

        # Step 1 & 2: Identify sources and validate available metadata
        validations: list[dict[str, Any]] = [
            validate_source_metadata(src) for src in sources
        ]
        deficiencies: list[str] = [
            d for val in validations for d in val["deficiencies"]
        ]

        # Step 3 & 4: Apply requested citation style and generate formatted references
        formatted_refs: list[dict[str, str]] = [
            format_source_reference(src, style=style, index=idx + 1)
            for idx, src in enumerate(sources)
        ]

        in_text_citations = [f["in_text"] for f in formatted_refs]
        reference_entries = [f["reference"] for f in formatted_refs]

        # Step 5 & 6: Prompt LLM for enhanced formatting while enforcing no fabrication
        context_doc = (
            request.input.get("document_context")
            or request.input.get("context_text")
            or ""
        )
        sources_summary = "\n".join(
            f"Source {i+1}: {src}" for i, src in enumerate(sources)
        )
        validation_summary = "\n".join(
            f"Source {i+1} ({val['title']}): Missing: {val['missing_fields']} | Deficiencies: {val['deficiencies']}"
            for i, val in enumerate(validations)
        )

        prompt = (
            f"Requested Citation Style: {style}\n\n"
            f"Input Sources:\n{sources_summary}\n\n"
            f"Metadata Validation:\n{validation_summary}\n\n"
        )
        if context_doc:
            prompt += f"Document Context:\n{context_doc}\n\n"

        prompt += (
            "Tasks:\n"
            "1. Format each source into the requested citation style.\n"
            "2. Provide in-text citations and reference list entries.\n"
            "3. Report any incomplete or missing metadata deficiencies.\n"
            "CRITICAL RULE: NEVER fabricate or invent missing authors, publication dates, DOIs, or titles."
        )

        llm = self.llm_service or get_llm_service()
        try:
            llm_text = await llm.generate_text(
                prompt=prompt,
                system_prompt=(
                    "You are an academic citation and publishing specialist. "
                    "Format reference lists accurately per style guidelines and strictly "
                    "never fabricate missing bibliographic metadata."
                ),
            )
        except Exception as exc:
            logger.exception("CitationAgent LLM call failed", exc_info=exc)
            return AgentResponse(
                execution_id=request.execution_id,
                agent_id=self.agent_id,
                status=ExecutionStatus.FAILED,
                error=f"LLM citation generation failed: {exc}",
            )

        evidence = list(request.context.documents) if request.context else []
        response_sources = list(request.context.sources) if request.context else sources

        warnings: list[str] = []
        if deficiencies:
            warnings.append(
                f"Identified {len(deficiencies)} metadata deficiency item(s) across {len(sources)} source(s)."
            )

        return AgentResponse(
            execution_id=request.execution_id,
            agent_id=self.agent_id,
            status=ExecutionStatus.COMPLETED,
            result={
                "style": style,
                "in_text_citations": in_text_citations,
                "reference_entries": reference_entries,
                "formatted_citations": "\n".join(reference_entries),
                "validation": {
                    "total_sources": len(sources),
                    "validations": validations,
                    "deficiencies": deficiencies,
                    "all_complete": all(v["is_complete"] for v in validations),
                },
                "formatted_text": llm_text,
            },
            evidence=evidence,
            sources=response_sources,
            confidence=0.95 if all(v["is_complete"] for v in validations) else 0.80,
            warnings=warnings,
        )
