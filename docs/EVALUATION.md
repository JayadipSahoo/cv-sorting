# Evaluation Plan

## Research Question

Can a hybrid LLM-based semantic matching system improve candidate ranking over keyword-based screening while providing interpretable evidence?

## Dataset

Labeled corpus: `data/evaluation/dataset_v1.json` (see `data/evaluation/README.md`).

- 2 jobs (backend, frontend)
- 5 candidates per job
- Graded relevance labels 0–3 (hand-assigned)
- Optional `llm_stub_response` per candidate for offline LLM baseline runs

## Systems to Compare

### Baseline 1 — Keyword
Exact/normalized skill and keyword overlap (`app.evaluation.baselines.keyword`).

### Baseline 2 — Embedding
Semantic similarity between JD and candidate representations (`EmbeddingMatcher`).

### System 3 — LLM
LLM requirement-level evaluation; ranking score = mean requirement score (or recommendation fallback). Offline: dataset stubs. Live: Ollama.

### System 4 — Hybrid
Rules + embeddings via `HybridScoreEngine` (LLM does **not** set final rank).

## Metrics

Implemented in `app.evaluation.metrics`:

- Precision / Recall (full ranked list)
- Precision@K / Recall@K
- Mean Average Precision (MAP)
- NDCG / NDCG@K

Binary metrics use `relevance >= threshold` (default 2). NDCG uses graded labels.

If a system cannot produce rankings, metrics are reported as `null` (unavailable). Results are never manufactured.

## Experimental Variables

Supported via `scripts/run_evaluation.py`:

| Flag | Purpose |
|------|---------|
| `--systems` | Subset of keyword,embedding,llm,hybrid |
| `--embedding-mode` | `fake` (CI) or `live` |
| `--llm-mode` | `stub` (CI) or `live` |
| `--prompt-version` | Prompt filename |
| `--weights-profile` | `default` or `equal` hybrid weights |
| `--ks` | Cutoffs for @K metrics |
| `--relevance-threshold` | Binary relevance cutoff |

Model × prompt matrices (latency, extraction quality, robustness): see `docs/EXPERIMENTS.md` and `scripts/run_model_prompt_experiments.py`.

## Run

From repo root with the backend venv active:

```bash
cd backend
python ../scripts/run_evaluation.py
python ../scripts/run_evaluation.py --weights-profile equal --experiment-id equal_weights
python ../scripts/run_model_prompt_experiments.py --experiment-id offline_prompt_compare
```

Artifacts: `data/evaluation/results/<experiment_id>.json` containing configuration, model/prompt/weight settings, per-query rankings, and aggregate metrics.

Model/prompt tables: `data/evaluation/experiments/results/<id>.{json,csv}`.

## Rules

Never manufacture labels or results.

Store experiment configuration and outputs so results can be reproduced.
