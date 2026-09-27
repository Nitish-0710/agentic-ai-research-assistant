from __future__ import annotations

from abc import ABC, abstractmethod

from typing import TYPE_CHECKING

from app.ai.agents.contracts import (
    AgentDefinition,
    AgentRequest,
    AgentResponse,
    AgentStatus,
)

if TYPE_CHECKING:
    from app.ai.llm.service import LLMService


class BaseAgent(ABC):
    """Common abstract base class for all specialized agents per TDD §25.2."""

    def __init__(
        self,
        definition: AgentDefinition,
        llm_service: LLMService | None = None,
    ) -> None:
        self.definition = definition
        self.llm_service = llm_service

    @property
    def agent_id(self) -> str:
        return self.definition.agent_id

    @property
    def name(self) -> str:
        return self.definition.name

    @property
    def version(self) -> str:
        return self.definition.version

    @property
    def capabilities(self) -> list[str]:
        return self.definition.capabilities

    @property
    def allowed_tools(self) -> list[str]:
        return self.definition.allowed_tools

    @property
    def status(self) -> AgentStatus:
        return self.definition.status

    def validate_request(self, request: AgentRequest) -> None:
        """Validate that the request is addressed to this agent and complies

        with tool permissions per TDD §25.3 and §28.4.
        """
        if request.agent_id != self.agent_id:
            raise ValueError(
                f"Request target agent_id '{request.agent_id}' does not match "
                f"agent instance '{self.agent_id}'."
            )

        disallowed_tools = [
            tool for tool in request.allowed_tools if tool not in self.allowed_tools
        ]
        if disallowed_tools:
            raise ValueError(
                f"Request specifies tools not permitted for agent '{self.agent_id}': "
                f"{disallowed_tools}."
            )

    @abstractmethod
    async def execute(self, request: AgentRequest) -> AgentResponse:
        """Execute the assigned research task per TDD §25.2 and §30.3/§30.4."""
        raise NotImplementedError
