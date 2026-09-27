from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage

from app.ai.llm.contracts import LLMMessage, LLMRequest, LLMResponse
from app.ai.llm.exceptions import LLMConfigurationError, LLMProviderError
from app.core.config import get_settings


class LLMService(ABC):
    """Abstract base class for project-level LLM interactions per TDD §25."""

    @abstractmethod
    async def generate(self, request: LLMRequest) -> LLMResponse:
        """Generate a structured response for an LLMRequest."""
        ...

    async def generate_text(self, prompt: str, system_prompt: str = "") -> str:
        """Convenience helper to generate text from a prompt string."""
        request = LLMRequest(prompt=prompt, system_prompt=system_prompt)
        response = await self.generate(request)
        return response.content


class LangChainLLMService(LLMService):
    """LangChain-backed LLM service implementation.

    Decouples specialized agents from specific provider SDKs using LangChain
    abstractions.
    """

    def __init__(
        self,
        chat_model: Any,
        provider: str = "langchain",
        model_name: str = "",
    ) -> None:
        self.chat_model = chat_model
        self.provider = provider
        self.model_name = model_name or getattr(chat_model, "model_name", "unknown")

    def _convert_request_to_messages(self, request: LLMRequest) -> list[BaseMessage]:
        lc_messages: list[BaseMessage] = []

        if request.system_prompt:
            lc_messages.append(SystemMessage(content=request.system_prompt))

        for msg in request.messages:
            role = msg.role.lower()
            if role in {"system"}:
                lc_messages.append(SystemMessage(content=msg.content))
            elif role in {"user", "human"}:
                lc_messages.append(HumanMessage(content=msg.content))
            elif role in {"assistant", "ai"}:
                lc_messages.append(AIMessage(content=msg.content))
            else:
                lc_messages.append(HumanMessage(content=f"[{msg.role}]: {msg.content}"))

        if request.prompt:
            lc_messages.append(HumanMessage(content=request.prompt))

        return lc_messages

    async def generate(self, request: LLMRequest) -> LLMResponse:
        messages = self._convert_request_to_messages(request)
        if not messages:
            raise LLMProviderError(
                "LLMRequest must specify prompt, system_prompt, or messages."
            )

        kwargs: dict[str, Any] = {}
        if request.temperature is not None:
            kwargs["temperature"] = request.temperature
        if request.max_tokens is not None:
            kwargs["max_tokens"] = request.max_tokens
        if request.stop_sequences:
            kwargs["stop"] = request.stop_sequences

        try:
            model = self.chat_model.bind(**kwargs) if kwargs else self.chat_model
            result = await model.ainvoke(messages)
        except Exception as exc:
            raise LLMProviderError(
                f"LangChain LLM provider '{self.provider}' invocation failed: {exc}",
                details=str(exc),
            ) from exc

        content = result.content if hasattr(result, "content") else str(result)

        usage: dict[str, Any] = {}
        if hasattr(result, "response_metadata") and isinstance(
            result.response_metadata, dict
        ):
            token_usage = result.response_metadata.get(
                "token_usage"
            ) or result.response_metadata.get("usage")
            if isinstance(token_usage, dict):
                usage = token_usage

        return LLMResponse(
            content=str(content),
            raw_output=result,
            model_name=self.model_name,
            provider=self.provider,
            usage=usage,
            metadata=dict(request.metadata),
        )


class MockLLMService(LLMService):
    """Mock/stub LLM service implementation for automated testing and offline dev."""

    def __init__(
        self,
        default_response: str = "Mock LLM response.",
        responses: list[str] | None = None,
        provider: str = "mock",
        model_name: str = "mock-model",
    ) -> None:
        self.default_response = default_response
        self.responses = list(responses) if responses else []
        self.provider = provider
        self.model_name = model_name
        self.history: list[LLMRequest] = []

    async def generate(self, request: LLMRequest) -> LLMResponse:
        self.history.append(request)

        if self.responses:
            content = self.responses.pop(0)
        else:
            content = f"{self.default_response} Prompt: {request.prompt or 'N/A'}"

        return LLMResponse(
            content=content,
            raw_output={"mock_status": "success"},
            model_name=self.model_name,
            provider=self.provider,
            usage={"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20},
            metadata=dict(request.metadata),
        )


def get_llm_service(
    provider: str | None = None,
    model_name: str | None = None,
    api_key: str | None = None,
    temperature: float | None = None,
) -> LLMService:
    """Factory function to instantiate the configured LLMService per settings.

    Supports provider configurability ('openai', 'anthropic', 'mock') and loads
    credentials from Settings.
    """
    settings = get_settings()
    selected_provider = (provider or settings.default_llm_provider).lower()
    selected_model = model_name or settings.default_llm_model
    selected_temp = (
        temperature if temperature is not None else settings.llm_temperature
    )

    if selected_provider in {"mock", "stub", "fake", "test"}:
        return MockLLMService(provider=selected_provider, model_name=selected_model)

    if selected_provider in {"openai", "chatgpt"}:
        key = api_key or settings.openai_api_key
        if not key or not key.strip():
            raise LLMConfigurationError(
                "OpenAI API key is missing. Set OPENAI_API_KEY environment variable or settings."
            )
        try:
            from langchain_openai import ChatOpenAI

            model = ChatOpenAI(
                model=selected_model,
                api_key=key,
                temperature=selected_temp,
            )
            return LangChainLLMService(
                chat_model=model, provider="openai", model_name=selected_model
            )
        except ImportError:
            try:
                from langchain.chat_models import init_chat_model

                model = init_chat_model(
                    selected_model,
                    model_provider="openai",
                    api_key=key,
                    temperature=selected_temp,
                )
                return LangChainLLMService(
                    chat_model=model, provider="openai", model_name=selected_model
                )
            except Exception as exc:
                raise LLMConfigurationError(
                    f"Failed to initialize OpenAI chat model: {exc}"
                ) from exc

    if selected_provider in {"anthropic", "claude"}:
        key = api_key or settings.anthropic_api_key
        if not key or not key.strip():
            raise LLMConfigurationError(
                "Anthropic API key is missing. Set ANTHROPIC_API_KEY environment variable or settings."
            )
        try:
            from langchain_anthropic import ChatAnthropic

            model = ChatAnthropic(
                model=selected_model,
                api_key=key,
                temperature=selected_temp,
            )
            return LangChainLLMService(
                chat_model=model, provider="anthropic", model_name=selected_model
            )
        except Exception as exc:
            raise LLMConfigurationError(
                f"Failed to initialize Anthropic chat model: {exc}"
            ) from exc

    raise LLMConfigurationError(
        f"Unsupported LLM provider '{selected_provider}'. Supported providers: 'openai', 'anthropic', 'mock'."
    )
