# Development Roadmap

## Phase 0 — Requirements and Architecture
Deliver:
- repository structure
- architecture
- domain models
- acceptance criteria
- local development instructions

Exit criteria:
- architecture documented
- test strategy documented
- no ambiguous core data model

## Phase 1 — Project Setup
Build:
- FastAPI project
- React project
- configuration management
- logging
- pytest
- database migration setup
- health endpoint

Exit criteria:
- backend starts
- frontend starts
- tests run
- health endpoint passes

## Phase 2 — Resume Ingestion
Build:
- PDF/DOCX upload
- file validation
- safe temporary storage
- text extraction
- extraction tests

Exit criteria:
- valid PDF and DOCX produce text
- invalid files fail gracefully
- oversized files are rejected

## Phase 3 — Structured Resume Extraction
Build:
- Resume Pydantic model
- deterministic fields where appropriate
- LLM extraction for semantic fields
- structured output validation
- extraction fixtures

Exit criteria:
- sample resumes produce valid structured objects
- malformed LLM output is handled

## Phase 4 — Job Description Extraction
Build:
- JD schema
- extraction pipeline
- required vs preferred requirement separation
- extraction tests

Exit criteria:
- sample JDs produce valid structured objects

## Phase 5 — Skill Normalization
Build:
- canonical skill representation
- alias handling
- conservative normalization
- tests for false equivalences

Exit criteria:
- common aliases normalize correctly
- distinct technologies are not incorrectly merged

## Phase 6 — Embedding Matching
Build:
- embedding service abstraction
- resume/JD representation
- cosine similarity
- similarity tests

Exit criteria:
- semantically related content scores above unrelated content
- embedding provider can be replaced

## Phase 7 — LLM Candidate Evaluation
Build:
- prompt templates
- LLM service abstraction
- structured JSON output
- requirement-level evaluation
- evidence extraction
- prompt-injection defenses

Exit criteria:
- valid structured evaluation
- retries/fallbacks
- no score without evidence or explicit missing-data reason

## Phase 8 — Hybrid Scoring and Ranking
Build:
- component scoring
- configurable weights
- final score
- deterministic ranking
- tie breaking

Exit criteria:
- ranking is reproducible
- component scores explain final score

## Phase 9 — Explainability
Build:
- candidate detail API
- requirement evidence
- strengths/gaps
- recommendation
- confidence/quality indicators where justified

Exit criteria:
- recruiter can understand why candidates ranked where they did

## Phase 10 — Recruiter UI
Build:
- JD upload/input
- multi-resume upload
- processing status
- ranked table
- candidate detail
- filters
- score breakdown

Exit criteria:
- complete happy-path demo works through browser

## Phase 11 — Evaluation and Experiments
Build:
- labeled evaluation dataset
- keyword baseline
- embedding baseline
- LLM system
- hybrid system
- Precision@K
- Recall@K
- MAP
- optionally NDCG
- model/prompt comparisons

Exit criteria:
- reproducible experiment scripts
- results saved as artifacts
- conclusions based on measurements

## Phase 12 — Packaging and Final Demo
Build:
- Docker
- docker-compose
- README
- troubleshooting
- example dataset
- example results
- final demo script
- report/presentation data

Exit criteria:
- fresh-machine setup is documented
- demo can be repeated
- repository contains required source, infrastructure, data, prompts, and documentation
