# System Architecture

## High-Level Flow

```text
                    React Frontend
                          |
                          v
                     FastAPI API
                          |
          +---------------+----------------+
          |               |                |
          v               v                v
    Resume Parser     JD Parser      File Manager
          |               |
          +-------+-------+
                  |
                  v
          Structured Models
                  |
                  v
          Skill Normalization
                  |
          +-------+--------+
          |                |
          v                v
      Rule Scoring     Embeddings
          |                |
          +-------+--------+
                  |
                  v
             LLM Matcher
                  |
                  v
          Hybrid Score Engine
                  |
                  v
            Ranking Engine
                  |
                  v
          Explainability Data
                  |
                  v
             React UI
```

## Architectural Boundaries

### Parsers
Convert raw documents into normalized structured objects via **OpenResumeParser** (PDF/DOCX; optional upstream pyresparser).

### Normalizer
Maps aliases and variants to canonical skills without incorrectly collapsing distinct skills.

### Matching Engine
Produces independent signals:
- required skill match
- preferred skill match
- experience match
- project relevance
- education relevance
- embedding similarity (**LlamaIndex**)

**LangChain** runs requirement-level LLM evaluation (ChatOllama → local Ollama) and feeds **explainability**. It is not a separate weighted hybrid component. There is no direct Ollama HTTP client.

### Scoring Engine
Combines rule + embedding signals using explicit configurable weights.

Initial illustrative weights:
- required skills: 35%
- experience: 25%
- projects: 15%
- education: 10%
- preferred skills: 10%
- semantic similarity: 5%

These are starting defaults, not experimentally proven values. They must be configurable and evaluated.

### Ranking Engine
Sorts candidates by final score and applies deterministic tie-breaking.

### Explainability
Stores:
- requirement
- score
- evidence
- strengths
- gaps
- recommendation

## Target API Surface

Initial endpoints:

POST /api/v1/resumes/upload
POST /api/v1/jobs
DELETE /api/v1/jobs/{job_id}
POST /api/v1/matches
GET  /api/v1/matches/{match_id}
GET  /api/v1/candidates/{candidate_id}
DELETE /api/v1/candidates/{candidate_id}
GET  /api/v1/health

## Persistence (MVP)

Domain entities (jobs, candidates, match explanations) persist as **JSON files under `UPLOAD_DIR`**, not as Postgres JSONB rows. Postgres is used for app/health scaffolding (SQLAlchemy/Alembic); switching domain stores to Postgres is a future hardening step.

Match creation completes **synchronously** inside `POST /matches` (response is still `202` for poll-compatible clients). Status is typically `completed` when the response returns; clients may still poll `GET /matches/{id}`.

Names may change if the implementation has a strong reason; update this document when they do.

## Data Flow Rule

Never pass arbitrary raw resume text through multiple services unnecessarily. Parse once, store structured representation, and use the smallest relevant text needed for each downstream operation.
