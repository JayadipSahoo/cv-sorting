#!/usr/bin/env python3
"""Run model and prompt comparison experiments (prompts.md Phase 12).

Offline (CI / no GPU):
  cd backend && python ../scripts/run_model_prompt_experiments.py

Live (local Ollama models):
  cd backend && python ../scripts/run_model_prompt_experiments.py --mode live
  cd backend && python ../scripts/run_model_prompt_experiments.py --mode live --models llama3.2,mistral

Artifacts:
  data/evaluation/experiments/results/<id>.json
  data/evaluation/experiments/results/<id>.csv
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def _ensure_backend_on_path() -> Path:
    repo_root = Path(__file__).resolve().parents[1]
    backend = repo_root / "backend"
    if str(backend) not in sys.path:
        sys.path.insert(0, str(backend))
    return repo_root


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Model/prompt experiment matrix")
    parser.add_argument("--mode", choices=("offline", "live"), default="offline")
    parser.add_argument(
        "--models",
        default="",
        help="Comma-separated Ollama model names (live). Empty = auto-discover.",
    )
    parser.add_argument(
        "--prompt-ids",
        default="v1,v2",
        help="Comma-separated prompt bundle ids (v1,v2)",
    )
    parser.add_argument("--experiment-id", default=None)
    parser.add_argument("--results-dir", type=Path, default=None)
    parser.add_argument("--dataset", type=Path, default=None)
    parser.add_argument("--extraction-cases", type=Path, default=None)
    parser.add_argument(
        "--fake-delay-ms",
        type=float,
        default=2.0,
        help="Synthetic per-call delay for offline latency measurement",
    )
    return parser.parse_args()


def main() -> int:
    repo_root = _ensure_backend_on_path()
    args = parse_args()

    from app.config import get_settings
    from app.evaluation.experiments import ExperimentMatrixConfig, run_model_prompt_experiments

    settings = get_settings()
    models = tuple(m.strip() for m in args.models.split(",") if m.strip())
    prompt_ids = tuple(p.strip() for p in args.prompt_ids.split(",") if p.strip())
    results_dir = args.results_dir or (
        repo_root / "data" / "evaluation" / "experiments" / "results"
    )

    artifact = run_model_prompt_experiments(
        settings,
        ExperimentMatrixConfig(
            mode=args.mode,
            models=models,
            prompt_ids=prompt_ids,
            dataset_path=args.dataset,
            extraction_cases_path=args.extraction_cases,
            results_dir=results_dir.resolve(),
            experiment_id=args.experiment_id,
            fake_delay_seconds=max(0.0, args.fake_delay_ms / 1000.0),
        ),
    )

    print(f"Status: {artifact.get('status')}")
    print(f"JSON: {artifact.get('artifact_json')}")
    print(f"CSV:  {artifact.get('artifact_csv')}")
    for line in artifact.get("conclusions") or []:
        print(f"- {line}")
    if artifact.get("status") == "unavailable":
        print(artifact.get("reason") or "unavailable")
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
