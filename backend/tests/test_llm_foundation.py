from __future__ import annotations

import asyncio
from typing import Any

import pytest
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult

from app.ai.agents.base_agent import BaseAgent
from app.ai.agents.contracts import AgentDefinition, AgentRequest, AgentResponse, ExecutionStatus
from app.ai.llm import (
    LangChainLLMService,
    LLMConfigurationError,
    LLMError,
    LLMMessage,
    LLMProviderError,
    LLMRequest,
    LLMResponse,
    MockLLMService,
    get_llm_service,
)
from app.core.config import get_settings


class FakeLangChainChatModel(BaseChatModel):
    """Fake LangChain ChatModel implementation for offline test isolation."""

    canned_response: str = "Fake LangChain response."
    last_messages: list[BaseMessage] = []

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        self.last_messages = messages
        message = AIMessage(content=self.canned_response)
        generation = ChatGeneration(message=message)
        return ChatResult(generations=[generation])

    @property
    def _llm_type(self) -> str:
        return "fake_chat_model"


# ============================================================================
# 1. LLM Contracts and Data Structure Tests
# ============================================================================


def test_llm_request_creation():
    """Verify LLMRequest initialization, field defaults, and custom values."""
    req = LLMRequest(prompt="Explain quantum computing")
    assert req.prompt == "Explain quantum computing"
    assert req.system_prompt == ""
    assert req.messages == []
    assert req.temperature is None
    assert req.max_tokens is None
    assert req.stop_sequences == []
    assert req.metadata == {}

    msg1 = LLMMessage(role="system", content="You are a physics expert.")
    msg2 = LLMMessage(role="user", content="What is spin?")
    custom_req = LLMRequest(
        system_prompt="System instructions",
        messages=[msg1, msg2],
        temperature=0.7,
        max_tokens=100,
        stop_sequences=["END"],
        metadata={"trace_id": "req-123"},
    )
    assert custom_req.system_prompt == "System instructions"
    assert len(custom_req.messages) == 2
    assert custom_req.temperature == 0.7
    assert custom_req.max_tokens == 100
    assert custom_req.stop_sequences == ["END"]
    assert custom_req.metadata["trace_id"] == "req-123"


def test_llm_response_creation():
    """Verify LLMResponse initialization, defaults, and usage payload."""
    resp = LLMResponse(content="Quantum computing uses qubits.")
    assert resp.content == "Quantum computing uses qubits."
    assert resp.raw_output is None
    assert resp.model_name == ""
    assert resp.provider == ""
    assert resp.usage == {}
    assert resp.metadata == {}

    custom_resp = LLMResponse(
        content="Detailed response",
        raw_output={"id": "chunk-1"},
        model_name="mock-v1",
        provider="mock",
        usage={"prompt_tokens": 5, "completion_tokens": 15, "total_tokens": 20},
        metadata={"cost": 0.001},
    )
    assert custom_resp.model_name == "mock-v1"
    assert custom_resp.provider == "mock"
    assert custom_resp.usage["total_tokens"] == 20
    assert custom_resp.metadata["cost"] == 0.001


# ============================================================================
# 2. MockLLMService Tests (Zero Network / No API Key)
# ============================================================================


def test_mock_llm_service_instantiation_and_generation():
    """Verify MockLLMService generates expected response without an API key."""
    service = MockLLMService(default_response="Mock answer")

    req = LLMRequest(prompt="What is entanglement?")
    resp = asyncio.run(service.generate(req))

    assert isinstance(resp, LLMResponse)
    assert "Mock answer" in resp.content
    assert resp.provider == "mock"
    assert resp.model_name == "mock-model"
    assert resp.usage["total_tokens"] == 20
    assert len(service.history) == 1
    assert service.history[0].prompt == "What is entanglement?"


def test_mock_llm_service_canned_responses():
    """Verify MockLLMService returns canned responses sequentially."""
    service = MockLLMService(responses=["First response", "Second response"])

    resp1 = asyncio.run(service.generate(LLMRequest(prompt="Q1")))
    resp2 = asyncio.run(service.generate(LLMRequest(prompt="Q2")))

    assert resp1.content == "First response"
    assert resp2.content == "Second response"


def test_mock_llm_service_generate_text_helper():
    """Verify generate_text convenience helper returns string content."""
    service = MockLLMService(default_response="Convenience content")

    text = asyncio.run(service.generate_text(prompt="Summary please", system_prompt="Sys"))
    assert isinstance(text, str)
    assert "Convenience content" in text


# ============================================================================
# 3. LangChainLLMService Integration Tests
# ============================================================================


def test_langchain_llm_service_invocations():
    """Verify LangChainLLMService translates LLMRequest to LangChain messages and invokes model."""
    fake_model = FakeLangChainChatModel(canned_response="LangChain test response")
    service = LangChainLLMService(chat_model=fake_model, provider="test_provider", model_name="fake_model")

    req = LLMRequest(
        system_prompt="Be concise.",
        messages=[LLMMessage(role="user", content="Hello!")],
        prompt="Explain photons.",
    )
    resp = asyncio.run(service.generate(req))

    assert isinstance(resp, LLMResponse)
    assert resp.content == "LangChain test response"
    assert resp.provider == "test_provider"
    assert resp.model_name == "fake_model"

    # Verify message conversion
    assert len(fake_model.last_messages) == 3
    assert fake_model.last_messages[0].content == "Be concise."
    assert fake_model.last_messages[1].content == "Hello!"
    assert fake_model.last_messages[2].content == "Explain photons."


def test_langchain_llm_service_empty_request_error():
    """Verify LLMProviderError is raised if an LLMRequest has no content/messages."""
    fake_model = FakeLangChainChatModel()
    service = LangChainLLMService(chat_model=fake_model)

    req = LLMRequest()
    with pytest.raises(LLMProviderError, match="LLMRequest must specify prompt"):
        asyncio.run(service.generate(req))


# ============================================================================
# 4. Provider Configuration & Factory Tests
# ============================================================================


def test_get_llm_service_mock_factory():
    """Verify get_llm_service returns MockLLMService when provider is 'mock'."""
    service = get_llm_service(provider="mock")
    assert isinstance(service, MockLLMService)
    assert service.provider == "mock"


def test_get_llm_service_missing_api_key_error():
    """Verify LLMConfigurationError is raised when API key is missing for OpenAI/Anthropic."""
    with pytest.raises(LLMConfigurationError, match="OpenAI API key is missing"):
        get_llm_service(provider="openai", api_key="")

    with pytest.raises(LLMConfigurationError, match="Anthropic API key is missing"):
        get_llm_service(provider="anthropic", api_key="")


def test_get_llm_service_unsupported_provider():
    """Verify LLMConfigurationError is raised for unknown providers."""
    with pytest.raises(LLMConfigurationError, match="Unsupported LLM provider 'unknown_sdk'"):
        get_llm_service(provider="unknown_sdk")


# ============================================================================
# 5. Compatibility & BaseAgent Integration Tests
# ============================================================================


class DummyResearchAgent(BaseAgent):
    """Concrete test agent using LLMService."""

    async def execute(self, request: AgentRequest) -> AgentResponse:
        self.validate_request(request)
        prompt = request.objective
        if self.llm_service:
            llm_res = await self.llm_service.generate_text(prompt)
            result = {"summary": llm_res}
        else:
            result = {"summary": "No LLM service attached"}

        return AgentResponse(
            execution_id=request.execution_id,
            agent_id=self.agent_id,
            status=ExecutionStatus.COMPLETED,
            result=result,
        )


def test_base_agent_compatibility_with_llm_service():
    """Verify BaseAgent integrates cleanly with LLMService without breaking contracts."""
    defn = AgentDefinition(
        agent_id="test_agent",
        name="Test Agent",
        version="1.0.0",
        capabilities=["research"],
    )
    llm = MockLLMService(default_response="Agent LLM output")
    agent = DummyResearchAgent(definition=defn, llm_service=llm)

    assert agent.llm_service is llm

    req = AgentRequest(
        workflow_id="wf-1",
        task_id="task-1",
        execution_id="exec-1",
        agent_id="test_agent",
        objective="Summarize findings",
    )
    res = asyncio.run(agent.execute(req))

    assert res.status == ExecutionStatus.COMPLETED
    assert "Agent LLM output" in res.result["summary"]
