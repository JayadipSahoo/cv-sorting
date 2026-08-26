# Evaluation Dataset

Labeled resumes and job descriptions for ranking experiments (Phase 11).

## Files

| Path | Purpose |
|------|---------|
| `dataset_v1.json` | Jobs, structured resumes, graded relevance labels, optional LLM stubs |
| `results/` | Experiment artifacts written by `scripts/run_evaluation.py` |

## Label scheme

Relevance is graded **0–3** per (job, candidate) pair:

| Grade | Meaning |
|-------|---------|
| 3 | Strong fit — should rank near the top |
| 2 | Relevant — clearly worth interviewing |
| 1 | Marginal — related skills only |
| 0 | Not relevant |

Binary metrics (Precision, Recall, P@K, R@K, MAP) treat a candidate as **relevant** when `relevance >= threshold` (default **2**). NDCG uses the graded labels.

## Provenance

Labels are **hand-assigned** for this synthetic capstone corpus. They are not scraped production hiring decisions. Do not invent metric numbers; only compute them from ranked outputs against these labels.

## LLM stubs

Each labeled candidate may include `llm_stub_response` so the LLM baseline can run offline without Ollama. Live LLM mode ignores stubs when `--llm-mode live` is set and Ollama is available.
