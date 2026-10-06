from __future__ import annotations

from typing import TYPE_CHECKING, Any

from app.ai.agents.base_agent import BaseAgent
from app.ai.agents.contracts import AgentDefinition, AgentStatus

if TYPE_CHECKING:
    from app.ai.llm.service import LLMService
    from app.ai.tools.registry import ToolRegistry


class AgentRegistry:
    """In-memory registry maintaining available agents and their definitions

    per TDD §21 and §24.4.
    """

    def __init__(self) -> None:
        self._agents: dict[str, BaseAgent] = {}
        self._definitions: dict[str, AgentDefinition] = {}

    def register(self, agent: BaseAgent | AgentDefinition) -> None:
        """Register an agent instance or agent definition per TDD §21.4."""
        if isinstance(agent, BaseAgent):
            self._agents[agent.agent_id] = agent
            self._definitions[agent.agent_id] = agent.definition
        elif isinstance(agent, AgentDefinition):
            self._definitions[agent.agent_id] = agent
            if agent.agent_id in self._agents:
                del self._agents[agent.agent_id]
        else:
            raise TypeError(
                "Agent must be an instance of BaseAgent or AgentDefinition."
            )

    def register_research_agents(
        self,
        llm_service: LLMService | None = None,
        tool_registry: ToolRegistry | None = None,
    ) -> None:
        """Register instances of research, outline, and writing specialized agents."""
        from app.ai.agents.citation import CitationAgent
        from app.ai.agents.conference import ConferenceAgent
        from app.ai.agents.journal import JournalAgent
        from app.ai.agents.literature_review import LiteratureReviewAgent
        from app.ai.agents.literature_search import LiteratureSearchAgent
        from app.ai.agents.outline import OutlineAgent
        from app.ai.agents.paper_analysis import PaperAnalysisAgent
        from app.ai.agents.research_gap import ResearchGapAgent
        from app.ai.agents.reviewer import ReviewerAgent
        from app.ai.agents.writing import WritingAgent

        self.register(
            LiteratureSearchAgent(llm_service=llm_service, tool_registry=tool_registry)
        )
        self.register(PaperAnalysisAgent(llm_service=llm_service))
        self.register(LiteratureReviewAgent(llm_service=llm_service))
        self.register(ResearchGapAgent(llm_service=llm_service))
        self.register(OutlineAgent(llm_service=llm_service))
        self.register(WritingAgent(llm_service=llm_service))
        self.register(CitationAgent(llm_service=llm_service))
        self.register(ConferenceAgent(llm_service=llm_service))
        self.register(JournalAgent(llm_service=llm_service))
        self.register(ReviewerAgent(llm_service=llm_service))

    def unregister(self, agent_id: str) -> bool:
        """Unregister an agent by ID. Returns True if removed, False otherwise."""
        removed = False
        if agent_id in self._definitions:
            del self._definitions[agent_id]
            removed = True
        if agent_id in self._agents:
            del self._agents[agent_id]
            removed = True
        return removed

    def get(self, agent_id: str) -> BaseAgent | None:
        """Retrieve a registered BaseAgent instance by ID."""
        return self._agents.get(agent_id)

    def get_definition(self, agent_id: str) -> AgentDefinition | None:
        """Retrieve an AgentDefinition by ID."""
        return self._definitions.get(agent_id)

    def list_agents(self) -> list[AgentDefinition]:
        """List definitions for all registered agents."""
        return list(self._definitions.values())

    def get_available_agents(self) -> list[AgentDefinition]:
        """List definitions for all agents currently in AVAILABLE status

        per TDD §21.6.
        """
        return [
            defn
            for defn in self._definitions.values()
            if defn.status == AgentStatus.AVAILABLE
        ]

    def find_candidates(
        self, required_capabilities: list[str]
    ) -> list[AgentDefinition]:
        """Find available agent candidates matching required capabilities

        per TDD §24.4.
        """
        return [
            agent
            for agent in self.get_available_agents()
            if all(cap in agent.capabilities for cap in required_capabilities)
        ]


def register_research_agents(
    registry: AgentRegistry,
    llm_service: Any | None = None,
    tool_registry: Any | None = None,
) -> None:
    """Register instances of all four Phase 5 knowledge research agents into registry."""
    registry.register_research_agents(
        llm_service=llm_service, tool_registry=tool_registry
    )


def get_default_agent_registry() -> AgentRegistry:
    """Build and return a default configured AgentRegistry populated with research agents,

    ToolRegistry, and LLMService per TDD §21 & §28.
    """
    from app.ai.llm.exceptions import LLMConfigurationError
    from app.ai.llm.service import MockLLMService, get_llm_service
    from app.ai.tools.academic_search import (
        AcademicSearchTool,
        MockAcademicSearchProvider,
        SemanticScholarSearchProvider,
    )
    from app.ai.tools.registry import ToolRegistry
    from app.core.config import get_settings

    settings = get_settings()

    if settings.semantic_scholar_api_key and settings.semantic_scholar_api_key.strip():
        search_provider = SemanticScholarSearchProvider(
            api_key=settings.semantic_scholar_api_key.strip()
        )
    else:
        search_provider = MockAcademicSearchProvider()

    tool_registry = ToolRegistry()
    tool_registry.register(AcademicSearchTool(provider=search_provider))

    try:
        llm_service = get_llm_service()
    except LLMConfigurationError:
        llm_service = MockLLMService()

    registry = AgentRegistry()
    registry.register_research_agents(
        llm_service=llm_service,
        tool_registry=tool_registry,
    )
    return registry
