from __future__ import annotations

from typing import Any

import httpx

from app.config import Settings


def list_ollama_models(settings: Settings, *, timeout_seconds: float = 3.0) -> dict[str, Any]:
    """Probe local Ollama for available models. Never invent model names."""
    url = f"{settings.ollama_base_url.rstrip('/')}/api/tags"
    try:
        with httpx.Client(timeout=timeout_seconds) as client:
            response = client.get(url)
            response.raise_for_status()
            payload = response.json()
    except Exception as exc:  # noqa: BLE001
        return {
            "available": False,
            "models": [],
            "error": str(exc),
            "status": "unavailable",
        }

    models: list[str] = []
    for item in payload.get("models") or []:
        name = item.get("name") or item.get("model")
        if isinstance(name, str) and name.strip():
            models.append(name.strip())

    return {
        "available": True,
        "models": sorted(set(models)),
        "error": None,
        "status": "measured",
    }
