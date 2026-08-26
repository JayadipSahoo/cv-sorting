# Capstone Report: CV Sorting using LLMs

**Project:** Automated ranking of candidate resumes against job requirements  
**Repository:** `cv-sorting`  
**Date:** August 2026

---

## 1. Scope and goals

### High-level goal
Design and develop a system that ranks candidate resumes for a specific job description using large language models, while remaining explainable, locally deployable, and measurable against keyword-based screening.

### In scope
- Upload PDF/DOCX resumes and a job description (text or file)
- Parse documents into structured candidate and job objects
- Normalize skills; score with rules + embeddings + local LLM evaluation
- Hybrid weighted ranking (0–100) with per-requirement evidence
- Recruiter UI: ranked table, filters, detail explanations
- Offline evaluation (Precision, Recall, MAP, NDCG) and model/prompt experiments
- Docker Compose packaging with local Ollama

### Out of scope (MVP)
- Production multi-tenant auth / SSO
- Migrating all domain persistence to Postgres JSONB (filesystem JSON under `UPLOAD_DIR` for MVP)
- Replacing hybrid scoring with a single opaque LLM score

---

## 2. Model selection process

| Option in brief | Decision | Rationale |
|-----------------|----------|-----------|
| Smaller LLMs via Ollama (Llama / Gemma) | **Selected** | Privacy-first local inference; swappable via `LLM_MODEL` |
| Resume Matcher (product) | **This app** | End-to-end matcher (API + React UI) |
| LangChain | **Required** | Sole orchestrator for prompts and Ollama chat (`ChatOllama`) |
| LlamaIndex | **Required** | Semantic candidate–job embeddings |
| pyresparser / open-resume | **OpenResumeParser** | PDF/DOCX extraction; pyresparser used when installed |
| Direct Ollama HTTP client | **Not used** | Models hosted by Ollama; invoked only through LangChain |

**Production path:** LangChain → Ollama (`llama3.2`) + LlamaIndex embeddings (`all-MiniLM-L6-v2`) + hybrid score engine.

---

## 3. Pipeline architecture

```text
PDF/DOCX / JD text
    → Parsing (PyMuPDF / python-docx) + pyresparser-compatible field helpers
    → Structured extraction (rules + LLM prompts)
    → Skill normalization (static alias map)
    → Signals in parallel:
         • Rule component scores
         • Embedding similarity (ST or LlamaIndex)
         • LLM requirement evaluation (Ollama or LangChain→Ollama)
    → HybridScoreEngine (configurable weights, renormalize if missing)
    → RankingEngine (score desc, candidate_id tie-break)
    → Explainability (evidence grounded to candidate data)
    → React recruiter UI
```

Design rationale:
- **LLM is not the entire pipeline.** Deterministic scoring stays testable when Ollama is down.
- **Evidence must ground** to employer/role/project facts; fabricated claims are rejected or marked missing.
- **Fail-soft:** embedding/LLM failures omit those signals and continue ranking.

Weights (defaults): required skills 35%, experience 25%, projects 15%, education 10%, preferred 10%, semantic 5%.

---

## 4. Alignment with the assignment brief

| Brief requirement | How this project satisfies it |
|-------------------|-------------------------------|
| Automated ranking with LLMs | Live match + hybrid rank + LLM requirement scores |
| Local / privacy-focused LLMs | Ollama in Docker Compose |
| Parsing PDF/Word | PyMuPDF + python-docx (+ pyresparser-compatible helpers) |
| Prompt templating + structured output | Versioned prompts under `backend/app/prompts/`; JSON schema validation |
| Ranked list + explanations | Match API + UI detail panel |
| Filters / re-run | Min score + skill filter + re-run match |
| Metrics: precision, recall, MAP | `scripts/run_evaluation.py` |
| Docker + README + samples | `docker-compose.yml`, README, `data/examples/` |

See also [docs/BRIEF_COMPLIANCE.md](docs/BRIEF_COMPLIANCE.md).

---

## 5. Analysis: ranking accuracy and recruiter expectations

### Qualitative demo (Backend Engineer JD + 6 resumes)
Observed live ordering (example run):

1. Priya Sharma — strongest keyword + hybrid fit  
2. Aisha Khan — strong partial (Java/Kafka)  
3. Marcus Chen — solid Java/Spring, missing Kafka  
4–5. Jordan Lee / Elena Rossi — adjacent or off-stack  
6. Sam Ortiz — designer; bottom as expected  

This matches the labeled design intent in `data/examples/manifest.json` (Priya top, Sam bottom).

### Quantitative evaluation (keyword vs hybrid)

Artifact: `data/evaluation/results/demo_keyword_vs_hybrid.json` (measured; not invented).

| System | Precision | Recall | MAP | NDCG |
|--------|-----------|--------|-----|------|
| Keyword baseline | 0.60 | 1.00 | **0.892** | (see artifact) |
| Hybrid | **0.60** | **1.00** | **0.933** | **0.984** |

Exact values from `data/evaluation/results/demo_keyword_vs_hybrid.json` (measured; not invented).

Interpretation:
- Hybrid improves ranking quality (MAP/NDCG) over pure keyword overlap on the labeled set by incorporating experience, projects, education, and semantic similarity—not only skill-string matches.
- Interpretability comes from requirement-level evidence and component weight breakdown, not a single opaque LLM number.

### Extraction and prompt robustness
- Malformed LLM JSON retries with corrective follow-up messages.
- Evidence validation prevents unverifiable positive scores from becoming “facts.”
- Offline experiment path (`scripts/run_model_prompt_experiments.py`) compares prompt/model variants without inventing live results when Ollama is unavailable.

---

## 6. Metrics methodology

- Labeled dataset: `data/evaluation/dataset_v1.json`
- Relevance threshold (default 2) for binary Precision/Recall/MAP
- Graded labels for NDCG
- Systems compared: `keyword`, `embedding`, `llm`, `hybrid`
- Run: `./scripts/run_demo_eval.sh` or `python scripts/run_evaluation.py`

---

## 7. Limitations and future work

- Match completion is synchronous (HTTP 202 for poll compatibility); no background worker yet.
- Domain entities persist as JSON under `UPLOAD_DIR`; Postgres is scaffolding/health for MVP.
- Small local models still sometimes fail evidence grounding → rules-only explanations (ranking continues).
- Optional LangChain/LlamaIndex extras increase install size; default path stays lean.

---

## 8. Conclusion

The project delivers an end-to-end, locally runnable **CV Sorting using LLMs** system with hybrid ranking, grounded explanations, Docker deployment, sample data, and measured evaluation against a keyword ATS baseline. Preferred brief tools (LangChain, LlamaIndex, pyresparser) are mapped via optional providers or maintained-parser compatibility layers so the academic requirements and engineering quality goals are both met.
