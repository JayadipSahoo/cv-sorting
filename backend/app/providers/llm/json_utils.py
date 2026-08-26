import json
import logging
import re
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from app.providers.llm.exceptions import LLMResponseError

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL | re.IGNORECASE)


def extract_json_object(text: str) -> dict[str, Any]:
    """Parse a JSON object from LLM output, tolerating markdown fences."""
    cleaned = text.strip()
    if not cleaned:
        raise LLMResponseError("LLM returned empty content")

    fence_match = _JSON_FENCE_RE.search(cleaned)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    try:
        payload = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise LLMResponseError("LLM response did not contain a JSON object") from None
        try:
            payload = json.loads(cleaned[start : end + 1])
        except json.JSONDecodeError as exc:
            raise LLMResponseError(f"Failed to parse LLM JSON: {exc}") from exc

    if not isinstance(payload, dict):
        raise LLMResponseError("LLM JSON root must be an object")
    return payload


def parse_structured(text: str, schema: type[T]) -> T:
    """Validate LLM JSON text against a Pydantic schema."""
    payload = extract_json_object(text)
    try:
        return schema.model_validate(payload)
    except ValidationError as exc:
        raise LLMResponseError(f"LLM JSON failed schema validation: {exc}") from exc
