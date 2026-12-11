from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage

from app.ai.llm.contracts import LLMMessage, LLMRequest, LLMResponse
from app.ai.llm.exceptions import LLMConfigurationError, LLMProviderError
from app.core.run_context import live_label, live_sink, record_tokens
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

        record_tokens(int(usage.get("total_tokens") or 0))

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


class OllamaLLMService(LLMService):
    """Local Ollama HTTP chat service with retry/backoff and token accounting."""

    def __init__(
        self,
        model_name: str = "llama3.1:8b",
        base_url: str = "http://localhost:11434",
        temperature: float = 0.0,
        num_ctx: int = 4096,
        max_retries: int = 2,
    ) -> None:
        self.model_name = model_name
        self.base_url = base_url.rstrip("/")
        self.temperature = temperature
        self.num_ctx = num_ctx
        self.max_retries = max_retries
        self.provider = "ollama"

    def _build_messages(self, request: LLMRequest) -> list[dict[str, str]]:
        messages: list[dict[str, str]] = []
        if request.system_prompt:
            messages.append({"role": "system", "content": request.system_prompt})
        for msg in request.messages:
            messages.append({"role": msg.role.lower(), "content": msg.content})
        if request.prompt:
            messages.append({"role": "user", "content": request.prompt})
        return messages

    async def _stream(
        self, client: Any, payload: dict[str, Any], sink: Any, label: str
    ) -> dict[str, Any]:
        """Same reply as a plain request, passing the text on as it arrives."""
        import json

        parts: list[str] = []
        pending = ""
        final: dict[str, Any] = {}
        async with client.stream(
            "POST", f"{self.base_url}/api/chat", json={**payload, "stream": True}
        ) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if not line.strip():
                    continue
                final = json.loads(line)
                piece = str((final.get("message") or {}).get("content") or "")
                parts.append(piece)
                pending += piece
                # a few updates a second are enough to read along
                if len(pending) >= 60:
                    sink(label, pending)
                    pending = ""
        if pending:
            sink(label, pending)
        return {**final, "message": {"content": "".join(parts)}}

    async def generate(self, request: LLMRequest) -> LLMResponse:
        import asyncio
        import httpx

        messages = self._build_messages(request)
        if not messages:
            raise LLMProviderError(
                "LLMRequest must specify prompt, system_prompt, or messages."
            )

        options: dict[str, Any] = {
            "temperature": (
                request.temperature if request.temperature is not None else self.temperature
            ),
            "num_ctx": self.num_ctx,
            # without a limit a small model can repeat itself for many minutes
            "num_predict": request.max_tokens or 2048,
        }
        if request.stop_sequences:
            options["stop"] = request.stop_sequences

        payload = {
            "model": self.model_name,
            "messages": messages,
            "stream": False,
            # reasoning models otherwise spend minutes, and the context window,
            # thinking before they answer
            "think": False,
            "options": options,
        }

        last_exc: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                async with httpx.AsyncClient(
                    timeout=httpx.Timeout(300.0, connect=10.0)
                ) as client:
                    sink, label = live_sink.get(), live_label.get()
                    if sink is not None and label is not None:
                        data = await self._stream(client, payload, sink, label)
                    else:
                        resp = await client.post(f"{self.base_url}/api/chat", json=payload)
                        resp.raise_for_status()
                        data = resp.json()

                content = str((data.get("message") or {}).get("content") or "")
                prompt_tokens = int(data.get("prompt_eval_count") or 0)
                completion_tokens = int(data.get("eval_count") or 0)
                record_tokens(prompt_tokens + completion_tokens)
                return LLMResponse(
                    content=content,
                    model_name=self.model_name,
                    provider=self.provider,
                    usage={
                        "prompt_tokens": prompt_tokens,
                        "completion_tokens": completion_tokens,
                        "total_tokens": prompt_tokens + completion_tokens,
                    },
                    metadata={"done_reason": data.get("done_reason")},
                )
            except Exception as exc:
                last_exc = exc
                if attempt < self.max_retries:
                    await asyncio.sleep(0.5 * (2**attempt))

        raise LLMProviderError(
            f"Ollama request failed after {self.max_retries + 1} attempts: {last_exc}"
        ) from last_exc


def extract_json_from_llm(raw: str) -> Any:
    """Extract and parse the first JSON object or array from an LLM response."""
    import json
    import re

    text = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()
    if "```" in text:
        parts = text.split("```")
        for part in parts[1::2]:
            candidate = part.lstrip("jsonJSON").strip()
            if candidate.startswith("{") or candidate.startswith("["):
                text = candidate
                break

    obj_idx = text.find("{")
    arr_idx = text.find("[")
    if obj_idx == -1 and arr_idx == -1:
        raise ValueError("No JSON object or array found in LLM response")

    if arr_idx != -1 and (obj_idx == -1 or arr_idx < obj_idx):
        start, end = arr_idx, text.rfind("]")
    else:
        start, end = obj_idx, text.rfind("}")

    if end <= start:
        raise ValueError("Malformed JSON boundaries in LLM response")
    return json.loads(text[start : end + 1])


def is_ollama_available(base_url: str | None = None) -> bool:
    """Quickly check whether a local Ollama server is reachable."""
    import httpx

    url = (base_url or get_settings().ollama_base_url).rstrip("/")
    try:
        resp = httpx.get(f"{url}/api/tags", timeout=5.0)
        return resp.status_code == 200
    except Exception:
        return False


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

    if selected_provider == "ollama":
        return OllamaLLMService(
            model_name=selected_model,
            base_url=settings.ollama_base_url,
            temperature=selected_temp,
            num_ctx=settings.ollama_num_ctx,
        )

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
