#!/usr/bin/env python3
"""Run Phase 11 ranking evaluation experiments.

Examples (from repo root, with backend venv active):

  cd backend && python ../scripts/run_evaluation.py
  cd backend && python ../scripts/run_evaluation.py --weights-profile equal --experiment-id equal_weights
  cd backend && python ../scripts/run_evaluation.py --systems keyword,hybrid --ks 1,3

Offline defaults use fake embeddings and LLM stubs from the dataset.
Live modes require Ollama / sentence-transformers respectively.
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
    parser = argparse.ArgumentParser(description="CV Sorting evaluation runner")
    parser.add_argument(
        "--dataset",
        type=Path,
        default=None,
        help="Path to labeled dataset JSON (default: data/evaluation/dataset_v1.json)",
    )
    parser.add_argument(
        "--systems",
        type=str,
        default="keyword,embedding,llm,hybrid",
        help="Comma-separated systems to run",
    )
    parser.add_argument(
        "--ks",
        type=str,
        default="1,3,5",
        help="Comma-separated K values for P@K / R@K / NDCG@K",
    )
    parser.add_argument(
        "--relevance-threshold",
        type=float,
        default=2.0,
        help="Minimum graded relevance counted as relevant for binary metrics",
    )
    parser.add_argument(
        "--embedding-mode",
        choices=("fake", "live"),
        default="fake",
        help="fake = deterministic FakeEmbeddingProvider; live = configured model",
    )
    parser.add_argument(
        "--llm-mode",
        choices=("stub", "live"),
        default="stub",
        help="stub = dataset llm_stub_response; live = Ollama",
    )
    parser.add_argument(
        "--prompt-version",
        default="candidate_evaluation_v1.txt",
        help="Prompt filename under app/prompts",
    )
    parser.add_argument(
        "--weights-profile",
        choices=("default", "equal"),
        default="default",
        help="Hybrid scoring weight profile for comparison experiments",
    )
    parser.add_argument(
        "--experiment-id",
        default=None,
        help="Artifact basename (default: exp_<utc timestamp>)",
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        default=None,
        help="Directory for JSON artifacts (default: data/evaluation/results)",
    )
    parser.add_argument(
        "--print-summary",
        action="store_true",
        default=True,
        help="Print aggregate metrics to stdout (default: true)",
    )
    return parser.parse_args()


def main() -> int:
    repo_root = _ensure_backend_on_path()
    args = parse_args()

    from app.config import get_settings
    from app.evaluation.dataset import default_dataset_path
    from app.evaluation.runner import ExperimentConfig, run_experiment

    dataset_path = args.dataset or default_dataset_path()
    if not dataset_path.is_file():
        # Try relative to repo root
        candidate = repo_root / "data" / "evaluation" / "dataset_v1.json"
        if candidate.is_file():
            dataset_path = candidate
        else:
            print(f"Dataset not found: {dataset_path}", file=sys.stderr)
            return 1

    results_dir = args.results_dir
    if results_dir is None:
        results_dir = repo_root / "data" / "evaluation" / "results"

    systems = tuple(item.strip() for item in args.systems.split(",") if item.strip())
    ks = tuple(int(item.strip()) for item in args.ks.split(",") if item.strip())

    settings = get_settings()
    config = ExperimentConfig(
        dataset_path=dataset_path.resolve(),
        systems=systems,
        ks=ks,
        relevance_threshold=args.relevance_threshold,
        embedding_mode=args.embedding_mode,
        llm_mode=args.llm_mode,
        prompt_version=args.prompt_version,
        weights_profile=args.weights_profile,
        experiment_id=args.experiment_id,
        results_dir=results_dir.resolve(),
    )

    artifact = run_experiment(settings, config)

    if args.print_summary:
        print(f"Artifact: {artifact['artifact_path']}")
        print(f"Dataset: {artifact['configuration']['dataset_id']} v{artifact['configuration']['dataset_version']}")
        for system, payload in artifact["systems"].items():
            metrics = payload["aggregate_metrics"]
            print(f"\n[{system}]")
            for key in ("precision", "recall", "map", "ndcg"):
                value = metrics.get(key)
                label = value if value is not None else "unavailable"
                if isinstance(label, float):
                    label = f"{label:.4f}"
                print(f"  {key}: {label}")
            for k, value in metrics.get("precision_at_k", {}).items():
                label = f"{value:.4f}" if isinstance(value, float) else "unavailable"
                print(f"  precision@{k}: {label}")
            for k, value in metrics.get("recall_at_k", {}).items():
                label = f"{value:.4f}" if isinstance(value, float) else "unavailable"
                print(f"  recall@{k}: {label}")
            for k, value in metrics.get("ndcg_at_k", {}).items():
                label = f"{value:.4f}" if isinstance(value, float) else "unavailable"
                print(f"  ndcg@{k}: {label}")
            notes = metrics.get("notes") or []
            for note in notes:
                print(f"  note: {note}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
