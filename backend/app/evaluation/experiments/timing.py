from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from app.providers.llm.base import LLMMessage, LLMProvider, LLMResponse


@dataclass
class TimedCall:
    elapsed_ms: float
    ok: bool
    error: str | None = None


class TimedLLMProvider(LLMProvider):
    """Wrap any LLMProvider and record per-call wall latency."""

    def __init__(self, inner: LLMProvider, *, model_label: str | None = None) -> None:
        self._inner = inner
        self._model_label = model_label
        self.calls: list[TimedCall] = []

    @property
    def model_label(self) -> str | None:
        return self._model_label

    def generate(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float | None = None,
        format_json: bool = False,
    ) -> LLMResponse:
        started = time.perf_counter()
        try:
            response = self._inner.generate(
                messages,
                temperature=temperature,
                format_json=format_json,
            )
            elapsed_ms = (time.perf_counter() - started) * 1000.0
            self.calls.append(TimedCall(elapsed_ms=elapsed_ms, ok=True))
            if self._model_label and not response.model:
                return LLMResponse(
                    content=response.content,
                    model=self._model_label,
                    raw=response.raw,
                )
            return response
        except Exception as exc:  # noqa: BLE001 — record then re-raise
            elapsed_ms = (time.perf_counter() - started) * 1000.0
            self.calls.append(
                TimedCall(elapsed_ms=elapsed_ms, ok=False, error=str(exc))
            )
            raise

    def latency_summary(self) -> dict[str, Any]:
        if not self.calls:
            return {
                "call_count": 0,
                "ok_count": 0,
                "error_count": 0,
                "latency_ms_mean": None,
                "latency_ms_p50": None,
                "latency_ms_max": None,
                "status": "unavailable",
            }
        ok = [c for c in self.calls if c.ok]
        times = sorted(c.elapsed_ms for c in self.calls)
        mid = times[len(times) // 2]
        return {
            "call_count": len(self.calls),
            "ok_count": len(ok),
            "error_count": len(self.calls) - len(ok),
            "latency_ms_mean": sum(times) / len(times),
            "latency_ms_p50": mid,
            "latency_ms_max": times[-1],
            "status": "measured",
        }
