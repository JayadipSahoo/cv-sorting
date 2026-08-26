import time

from app.providers.llm.base import LLMMessage, LLMProvider, LLMResponse


class FakeLLMProvider(LLMProvider):
    """Deterministic LLM stub for unit tests and offline experiments."""

    def __init__(
        self,
        responses: list[str] | None = None,
        *,
        error: Exception | None = None,
        delay_seconds: float = 0.0,
        model_name: str = "fake",
    ) -> None:
        self._responses = list(responses or [])
        self._error = error
        self._delay_seconds = delay_seconds
        self._model_name = model_name
        self.calls: list[list[LLMMessage]] = []

    def generate(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float | None = None,
        format_json: bool = False,
    ) -> LLMResponse:
        self.calls.append(messages)
        if self._delay_seconds > 0:
            time.sleep(self._delay_seconds)
        if self._error is not None:
            raise self._error
        if not self._responses:
            raise RuntimeError("FakeLLMProvider has no remaining responses")
        content = self._responses.pop(0)
        return LLMResponse(
            content=content,
            model=self._model_name,
            raw={"format_json": format_json},
        )
