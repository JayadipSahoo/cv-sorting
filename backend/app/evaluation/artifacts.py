from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def default_results_dir() -> Path:
    candidates = [
        Path("data/evaluation/results"),
        Path("../data/evaluation/results"),
        Path(__file__).resolve().parents[3] / "data" / "evaluation" / "results",
    ]
    for path in candidates:
        if path.parent.is_dir():
            path.mkdir(parents=True, exist_ok=True)
            return path.resolve()
    path = Path("data/evaluation/results")
    path.mkdir(parents=True, exist_ok=True)
    return path.resolve()


def write_experiment_artifact(
    payload: dict[str, Any],
    *,
    results_dir: Path | None = None,
    experiment_id: str | None = None,
) -> Path:
    results_dir = results_dir or default_results_dir()
    results_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    experiment_id = experiment_id or f"exp_{stamp}"
    path = results_dir / f"{experiment_id}.json"
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path
