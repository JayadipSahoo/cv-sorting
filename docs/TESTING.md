# Testing Strategy

## Overview

The CV Sorting system must remain testable even when the LLM or embedding providers are unavailable. Tests follow a pyramid structure with heavy unit coverage, targeted integration tests, and a small set of end-to-end scenarios.

```text
        ┌─────────────┐
        │  E2E / Demo │   few — full pipeline with sample data
        ├─────────────┤
        │ Integration │   API + DB + mocked LLM/embeddings
        ├─────────────┤
        │    Unit     │   parsers, normalizer, scoring, ranking
        └─────────────┘
```

## Test Locations

```text
backend/tests/
├── unit/           # Pure logic, no I/O
├── integration/    # API + DB + file system
└── fixtures/
    ├── resumes/    # Sample PDF/DOCX files
    ├── jobs/       # Sample JD text files
    └── expected/   # Expected structured output JSON
```

## Unit Tests

Test pure domain logic without external dependencies.

| Module | Key test cases |
|--------|---------------|
| Parsing | Valid PDF/DOCX extraction, corrupt file, empty document, scanned PDF (no text) |
| Skill normalizer | Alias resolution (`JS` → `JavaScript`), false-equivalence rejection (`React` ≠ `React Native`) |
| Scoring engine | Weighted sum correctness, weight renormalization when LLM unavailable, score bounds (0–100) |
| Ranking engine | Sort order, deterministic tie-break by candidate_id |
| Schema validation | Valid LLM JSON accepted, malformed JSON rejected, missing required fields rejected |
| Explainability | Evidence assembly from candidate fields, no evidence → no score |

Run: `pytest backend/tests/unit`

## Integration Tests

Test API endpoints, database round-trips, and file upload flows using FastAPI TestClient and a test PostgreSQL instance (or SQLite for lightweight runs).

| Area | Key test cases |
|------|---------------|
| Health endpoint | Returns 200 with expected payload |
| Resume upload | Valid file stored, metadata persisted, invalid file rejected |
| Job creation | Text and file input both produce structured Job |
| Match run | Creates match record, returns match_id, status transitions |
| Candidate detail | Returns full MatchResult with evidence |

Run: `pytest backend/tests/integration`

## Provider Contract Tests

LLM and embedding providers are tested through interface fakes.

| Provider | Approach |
|----------|----------|
| LLM (Ollama) | Mock returns predefined JSON; real Ollama tests marked `@pytest.mark.ollama` |
| Embeddings | Mock returns fixed vectors; optional local test with small model |
| Storage | Uses temporary directory; verifies path sanitization |

### Mocking policy

- **CI always mocks** LLM and Ollama — tests must pass without Ollama running
- **Optional local tests** marked `@pytest.mark.ollama` for manual verification
- Never assert on LLM-generated prose content; assert on schema validity, score bounds, and structural correctness

Run all non-Ollama tests: `pytest backend/tests -m "not ollama"`

## Fixtures

Sample files committed to the repository for reproducible tests:

| Fixture | Purpose |
|---------|---------|
| `fixtures/resumes/valid_backend.pdf` | Standard PDF extraction test |
| `fixtures/resumes/valid_backend.docx` | Standard DOCX extraction test |
| `fixtures/resumes/corrupt.pdf` | Graceful failure test |
| `fixtures/resumes/prompt_injection.pdf` | Security test |
| `fixtures/jobs/backend_engineer.txt` | JD extraction test |
| `fixtures/expected/resume_structured.json` | Extraction output comparison |

Fixtures are added incrementally as each phase is implemented.

## Evaluation Tests (Phase 11)

Separate from unit/integration tests. Reproducible experiment scripts compare systems:

| System | Description |
|--------|-------------|
| Baseline 1 — Keyword | Exact/normalized skill overlap |
| Baseline 2 — Embedding | Cosine similarity only |
| System 3 — LLM | Requirement-level LLM evaluation |
| System 4 — Hybrid | Rules + embeddings + LLM |

Metrics: Precision@K, Recall@K, MAP, optionally NDCG.

Run: `python scripts/run_evaluation.py`

Results saved as artifacts under `data/evaluation/results/`.

## Security Test Cases

| Scenario | Expected behavior |
|----------|-------------------|
| Prompt injection in resume text | System instructions unchanged; invented skills filtered against source text |
| Path traversal in filename | Rejected; safe storage path generated |
| Delete outside upload dir | `PATH_TRAVERSAL` error; file untouched |
| Oversized file upload | Rejected with clear error |
| Unsupported file type | Rejected before parsing |
| LLM hallucinated evidence | Rejected by evidence validation (must trace to candidate data) |
| Image-only / empty PDF | `EMPTY_DOCUMENT`; ingest status `extraction_failed` |
| Very long resume/JD | Truncated to `MAX_EXTRACTION_CHARS` before LLM |
| Inconsistent LLM recommendation | Hybrid recommendation kept; quality note recorded |
| Log fields with email/raw text | Redacted by structured logger |

Robustness regressions: `pytest backend/tests/unit/test_robustness_security.py`

## Frontend Tests

- Component unit tests for score display, filter logic, and API client
- Build check: `npm run build` must succeed
- Manual browser testing for happy-path demo (Phase 10)

## CI Expectations (Phase 1+)

On every change:

1. `pytest backend/tests -m "not ollama"` — all unit and integration tests
2. Lint/typecheck when configured (ruff, mypy)
3. `npm run build` — frontend compiles

Optional nightly or manual: `pytest backend/tests -m ollama` with local Ollama running.

## Definition of Done (Testing)

A phase's testing obligations are met when:

- New behavior has corresponding automated tests
- All existing tests pass
- No test depends on external services in CI (LLM, Ollama, real embeddings)
- Fixtures cover happy path and at least one failure mode per feature
