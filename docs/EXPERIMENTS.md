# Model and Prompt Experiments

Prompts.md Phase 12 (model/prompt comparisons). ROADMAP Phase 12 packaging is separate.

## Goals

Compare, with **measured** values only:

- ranking quality (MAP / NDCG from labeled eval set)
- extraction quality (field overlap vs golden cases)
- latency (wall-clock per LLM call)
- resource usage (process `ru_maxrss`, platform-dependent units)
- robustness (malformed JSON, timeout, missing sections, prompt-injection cases)

Never invent model results. If Ollama/models are missing, status is `unavailable`.

## Versioned prompts

| Bundle | Files |
|--------|-------|
| v1 | `candidate_evaluation_v1.txt`, `resume_extraction_v1.txt`, `job_extraction_v1.txt` |
| v2 | `candidate_evaluation_v2.txt`, `resume_extraction_v2.txt`, `job_extraction_v2.txt` |

v2 tightens evidence quoting, preferred-skill separation, and soft-skill filtering.

## Data

- Ranking labels: `data/evaluation/dataset_v1.json`
- Extraction goldens: `data/evaluation/experiments/extraction_cases.json`

## Run

```bash
cd backend

# Offline / CI (fake LLM + stubs)
python ../scripts/run_model_prompt_experiments.py --experiment-id offline_prompt_compare

# Live local models (hardware permitting)
python ../scripts/run_model_prompt_experiments.py --mode live --experiment-id live_models
python ../scripts/run_model_prompt_experiments.py --mode live --models llama3.2,mistral
```

## Artifacts

Written under `data/evaluation/experiments/results/`:

- `<id>.json` — full configuration, per-run metrics, conclusions
- `<id>.csv` — flat comparison table for reports/slides (`unavailable` for nulls)

## Conclusions

The runner emits conclusions only from measured rows (best MAP, best extraction quality, lowest latency). Offline conclusions are explicitly scoped to stub/fake providers.
