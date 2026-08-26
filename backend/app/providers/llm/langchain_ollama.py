"""LangChain-backed LLM provider (sole production LLM path).

Uses LangChain ``ChatOllama`` against a local Ollama server. There is no direct
Ollama HTTP client in this application.
"""

from __future__ import annotations

from typing import Any

from app.config import Settings
from app.providers.llm.base import LLMMessage, LLMProvider, LLMResponse
from app.providers.llm.exceptions import LLMResponseError, LLMUnavailableError


class LangChainOllamaProvider(LLMProvider):
    """Orchestrate chat completions via LangChain → local Ollama."""

    def __init__(self, settings: Settings, chat_model: Any | None = None) -> None:
        self._settings = settings
        self._chat_model = chat_model

    def _get_chat_model(self) -> Any:
        if self._chat_model is not None:
            return self._chat_model
        try:
            from langchain_ollama import ChatOllama
        except ImportError as exc:
            raise LLMUnavailableError(
                "langchain-ollama is required. Install backend dependencies "
                "(pip install -e .) so LangChain can reach Ollama."
            ) from exc

        self._chat_model = ChatOllama(
            model=self._settings.llm_model,
            base_url=self._settings.ollama_base_url.rstrip("/"),
            temperature=self._settings.llm_temperature,
        )
        return self._chat_model

    def _to_langchain_messages(self, messages: list[LLMMessage]) -> list[Any]:
        try:
            from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
        except ImportError:
            return [{"role": m.role, "content": m.content} for m in messages]

        converted: list[Any] = []
        for message in messages:
            if message.role == "system":
                converted.append(SystemMessage(content=message.content))
            elif message.role == "assistant":
                converted.append(AIMessage(content=message.content))
            else:
                converted.append(HumanMessage(content=message.content))
        return converted

    def generate(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float | None = None,
        format_json: bool = False,
    ) -> LLMResponse:
        model = self._get_chat_model()
        if temperature is not None and hasattr(model, "bind"):
            model = model.bind(temperature=temperature)
        if format_json and hasattr(model, "bind"):
            model = model.bind(format="json")

        try:
            result = model.invoke(self._to_langchain_messages(messages))
        except LLMUnavailableError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise LLMUnavailableError(f"LangChain Ollama request failed: {exc}") from exc

        content = getattr(result, "content", None)
        if not isinstance(content, str) or not content.strip():
            raise LLMResponseError("LangChain response missing text content")

        return LLMResponse(
            content=content,
            model=self._settings.llm_model,
            raw={"provider": "langchain", "content": content},
        )
