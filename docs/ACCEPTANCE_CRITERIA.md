# Acceptance Criteria

Per-phase exit criteria derived from the development roadmap. A phase is complete only when all criteria pass and automated tests run successfully.

## Phase 0 — Requirements and Architecture

- [x] Repository structure defined and scaffolded
- [x] Architecture documented (`ARCHITECTURE.md`)
- [x] Domain model documented (`DOMAIN_MODEL.md`, `docs/DOMAIN_SCHEMAS.md`)
- [x] Test strategy documented (`docs/TESTING.md`)
- [x] Local development instructions documented (`docs/DEVELOPMENT.md`)
- [x] API contract sketched (`docs/API.md`)
- [x] Configuration catalog documented (`docs/CONFIGURATION.md`)
- [x] No ambiguous core data model (score scale, entity relationships resolved)

## Phase 1 — Project Setup

- [x] FastAPI backend starts locally
- [x] React + Vite frontend starts locally
- [x] Configuration loaded from environment variables
- [x] Structured logging configured
- [x] pytest runs successfully
- [x] Alembic migration setup in place
- [x] `GET /api/v1/health` returns healthy status
- [x] Health endpoint and configuration behavior have automated tests
- [x] No secrets committed to the repository

## Phase 2 — Resume Ingestion

- [x] PDF upload and text extraction works (PyMuPDF)
- [x] DOCX upload and text extraction works (python-docx)
- [x] File type validation rejects unsupported formats
- [x] Oversized files are rejected with a clear error
- [x] Invalid/corrupt files fail gracefully
- [x] Safe temporary storage with path traversal protection
- [x] Extraction service is independently testable with fixtures

## Phase 3 — Structured Resume Extraction

- [x] Resume Pydantic model matches domain schema
- [x] Deterministic fields extracted where appropriate (contact via regex)
- [x] LLM extraction for semantic fields (skills, experience, projects, education)
- [x] All LLM output schema-validated
- [x] Malformed LLM output handled with retries and explicit failure status
- [x] Sample resumes produce valid structured objects (fixture tests)

## Phase 4 — Job Description Extraction

- [x] Job Pydantic model matches domain schema
- [x] JD extraction pipeline handles text input and file upload
- [x] Required vs preferred skills kept separate
- [x] Sample JDs produce valid structured objects (fixture tests)

## Phase 5 — Skill Normalization

- [x] Canonical skill representation defined
- [x] Static alias map handles common variants
- [x] Distinct technologies are not incorrectly merged
- [x] Normalization is independently testable

## Phase 6 — Embedding Matching

- [x] Embedding provider abstraction in place
- [x] Resume and JD text representations defined
- [x] Cosine similarity computed correctly
- [x] Semantically related content scores above unrelated content (fixture test)
- [x] Embedding provider can be replaced via interface

## Phase 7 — LLM Candidate Evaluation

- [x] Prompt templates versioned in files
- [x] LLM service abstraction with Ollama backend
- [x] Structured JSON output with schema validation
- [x] Requirement-level evaluation with evidence
- [x] Prompt-injection defenses (instruction/data separation)
- [x] Retries and fallbacks on malformed output
- [x] No score without evidence or explicit missing-data reason

## Phase 8 — Hybrid Scoring and Ranking

- [x] Component scores computed independently (required skills, experience, projects, education, preferred skills, semantic similarity)
- [x] Configurable weights via environment/config
- [x] Final score reproducible from stored component scores and weights
- [x] Deterministic ranking with tie-breaking (candidate_id)
- [x] Unavailable components (e.g. embeddings) renormalize weights excluding missing components
- [x] LLM requirement evaluation is best-effort for explainability (not a hybrid weight component)

## Phase 9 — Explainability

- [x] Candidate detail API returns requirement scores with evidence
- [x] Strengths, gaps, and recommendation included
- [x] Evidence traces to candidate data (no fabrication)
- [x] Missing information represented explicitly

## Phase 10 — Recruiter UI

- [x] JD input (text and/or file upload)
- [x] Multi-resume upload
- [x] Processing status display (match polling; match may complete synchronously)
- [x] Ranked candidate table
- [x] Candidate detail view with score breakdown
- [x] Required-skill filter
- [x] Complete happy-path demo works through browser

## Phase 11 — Evaluation and Experiments

- [x] Labeled evaluation dataset present
- [x] Keyword baseline implemented
- [x] Embedding baseline implemented
- [x] LLM-only system implemented
- [x] Hybrid system implemented
- [x] Metrics computed: Precision@K, Recall@K, MAP (optionally NDCG)
- [x] Reproducible experiment scripts with saved artifacts
- [x] Model/prompt/weight comparisons supported

## Phase 12 — Model and Prompt Experiments (prompts.md)

> Note: ROADMAP Phase 12 is packaging; this section tracks prompts.md Phase 12.

- [x] Versioned prompt bundles (v1 / v2)
- [x] Ranking / extraction / latency / resource / robustness measurements
- [x] Offline stub path and live Ollama path (unavailable when no models)
- [x] JSON + CSV experiment tables for report/presentation
- [x] Conclusions derived only from measured values

## Phase 13 — Robustness and Security (prompts.md)

- [x] Resume edge cases: empty, malformed, image-only/no-text, two-column, very long, missing sections
- [x] JD edge cases: short, long, ambiguous required/preferred, missing skills
- [x] LLM failures: invalid JSON, timeout, hallucinated evidence, inconsistent scores, prompt injection
- [x] Security: file validation, upload limits, safe filenames, path confinement, injection defense, PII-aware logging
- [x] Regression tests for discovered failure modes

## Phase 15 — Final Demo Preparation (prompts.md)

- [x] Deterministic demo dataset (`data/examples/`, 6 resumes + JD + manifest)
- [x] Demo covers JD → upload → match → processing → ranking → evidence → filter → methodology → keyword comparison
- [x] `docs/DEMO.md` with exact steps and expected behavior
- [x] No hard-coded fake production results in the application

## Phase 14 — Docker and Final Packaging (prompts.md / ROADMAP Phase 12)

- [x] Docker and docker-compose configuration
- [x] Fresh-machine setup documented
- [x] Example dataset and example results included
- [x] Demo script reproducible (`docs/DEMO.md`)
- [x] Troubleshooting guide in README / docs
- [x] Repository contains source, infrastructure, data, prompts, and documentation

## Phase 12 — Packaging and Final Demo (ROADMAP) — superseded checklist above
