from __future__ import annotations

from app.ai.agents.base_agent import BaseAgent
from app.ai.agents.contracts import AgentDefinition, AgentStatus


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
