from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class LLMMessage:
    role: str
    content: str


@dataclass(frozen=True)
class LLMResponse:
    content: str
    model: str
    raw: dict | None = None


class LLMProvider(ABC):
    """Abstraction over local/remote LLM backends."""

    @abstractmethod
    def generate(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float | None = None,
        format_json: bool = False,
    ) -> LLMResponse:
        """Generate a completion from a list of chat messages."""
