"""LangChain orchestration helpers for prompts and structured JSON output."""

from __future__ import annotations

from typing import Any


def build_chat_prompt(*, system: str, user: str) -> list[dict[str, str]]:
    """Build a simple chat prompt payload (LangChain message roles)."""
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


def render_langchain_prompt(template: str, **variables: str) -> str:
    """Render a prompt template via LangChain PromptTemplate when available."""
    try:
        from langchain_core.prompts import PromptTemplate
    except ImportError:
        # Fallback for environments missing langchain during pure unit tests
        rendered = template
        for key, value in variables.items():
            rendered = rendered.replace("{{" + key + "}}", value)
            rendered = rendered.replace("{" + key + "}", value)
        return rendered

    # Our on-disk prompts use {{var}} Mustache-style; normalize to LangChain {var}.
    lc_template = template
    for key in variables:
        lc_template = lc_template.replace("{{" + key + "}}", "{" + key + "}")
    prompt = PromptTemplate.from_template(lc_template, template_format="f-string")
    return prompt.format(**variables)


def parse_structured_with_langchain(raw: str, schema: type[Any]) -> Any:
    """Parse model JSON into a Pydantic schema (LangChain-oriented entrypoint)."""
    from app.providers.llm.json_utils import parse_structured

    return parse_structured(raw, schema)
