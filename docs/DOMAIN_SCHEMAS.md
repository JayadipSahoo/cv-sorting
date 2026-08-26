# Domain Schemas

Detailed field definitions, types, validation rules, and resolved ambiguities for the core domain model. See `DOMAIN_MODEL.md` for the conceptual overview.

## Score Scale

**Decision:** All scores use a **0–100** integer scale.

| Score type | Range | Notes |
|------------|-------|-------|
| Requirement score | 0–100 | Per individual requirement (skill, experience, etc.) |
| Component score | 0–100 | Per scoring component (required_skills, experience, etc.) |
| Overall score | 0–100 | Weighted sum of component scores |

The example in `DOMAIN_MODEL.md` showing `"score": 10` for a requirement is updated to the 0–100 scale (e.g. `"score": 95`).

## Candidate

| Field | Type | Required | Validation |
|-------|------|----------|------------|
| `candidate_id` | string | yes | Pattern: `C\d+`, auto-generated |
| `name` | string | yes | Min 1 char |
| `contact.email` | string | no | Email format if present |
| `contact.phone` | string | no | — |
| `skills` | string[] | yes | May be empty list |
| `experience` | Experience[] | yes | May be empty list |
| `education` | Education[] | yes | May be empty list |
| `projects` | Project[] | yes | May be empty list |
| `certifications` | Certification[] | yes | May be empty list |

### Experience

| Field | Type | Required | Validation |
|-------|------|----------|------------|
| `company` | string | yes | — |
| `role` | string | yes | — |
| `years` | float | no | >= 0 if present; null = unknown |
| `skills` | string[] | no | — |
| `responsibilities` | string[] | no | — |

### Education

| Field | Type | Required | Validation |
|-------|------|----------|------------|
| `degree` | string | yes | — |
| `field` | string | no | — |
| `institution` | string | no | — |

### Project

| Field | Type | Required | Validation |
|-------|------|----------|------------|
| `name` | string | yes | — |
| `description` | string | no | — |
| `technologies` | string[] | no | — |

### Certification

| Field | Type | Required | Validation |
|-------|------|----------|------------|
| `name` | string | yes | — |
| `issuer` | string | no | — |
| `year` | int | no | — |

## Job

| Field | Type | Required | Validation |
|-------|------|----------|------------|
| `job_id` | string | yes | Pattern: `JOB\d+`, auto-generated |
| `title` | string | yes | Min 1 char |
| `required_skills` | string[] | yes | May be empty list |
| `preferred_skills` | string[] | yes | May be empty list; kept separate from required |
| `responsibilities` | string[] | no | — |
| `experience_required_years` | float | no | >= 0 if present |
| `education_requirements` | string[] | no | — |
| `keywords` | string[] | no | — |

**Rule:** `required_skills` and `preferred_skills` must never be merged at any pipeline stage.

## MatchRun

| Field | Type | Required | Validation |
|-------|------|----------|------------|
| `match_id` | string | yes | Pattern: `M\d+`, auto-generated |
| `job_id` | string | yes | FK to Job |
| `candidate_ids` | string[] | yes | Min 1 candidate |
| `status` | enum | yes | `processing`, `completed`, `failed` |
| `created_at` | datetime | yes | UTC |
| `completed_at` | datetime | no | Set when status transitions to completed/failed |

## MatchResult

| Field | Type | Required | Validation |
|-------|------|----------|------------|
| `candidate_id` | string | yes | FK to Candidate |
| `job_id` | string | yes | FK to Job |
| `match_id` | string | yes | FK to MatchRun |
| `overall_score` | int | yes | 0–100 |
| `requirement_scores` | RequirementScore[] | yes | — |
| `component_scores` | ComponentScore[] | yes | — |
| `strengths` | string[] | yes | — |
| `gaps` | string[] | yes | — |
| `recommendation` | enum | yes | See recommendation enum below |
| `rank` | int | yes | 1-based rank within match run |

### RequirementScore

| Field | Type | Required | Validation |
|-------|------|----------|------------|
| `requirement` | string | yes | Skill name, experience criterion, etc. |
| `score` | int | yes | 0–100 |
| `evidence` | string | no | Must trace to candidate data; null if missing |
| `source` | enum | yes | `rule`, `embedding`, `llm` |

**Rule:** If `evidence` is null, `score` must reflect missing data (not penalized as zero unless explicitly configured).

### ComponentScore

| Field | Type | Required | Validation |
|-------|------|----------|------------|
| `component` | enum | yes | See component enum below |
| `raw_score` | int | yes | 0–100 |
| `weight` | float | yes | 0.0–1.0 |
| `weighted_score` | float | yes | `raw_score * weight` |

**Rule:** `overall_score = sum(component.weighted_score)` — must be reproducible from stored values.

### Enums

**Recommendation:**

| Value | Condition |
|-------|-----------|
| `Strong Match` | overall_score >= 80 |
| `Moderate Match` | overall_score >= 60 |
| `Weak Match` | overall_score >= 40 |
| `Poor Match` | overall_score < 40 |

**Scoring component:**

| Value | Default weight |
|-------|---------------|
| `required_skills` | 0.35 |
| `experience` | 0.25 |
| `projects` | 0.15 |
| `education` | 0.10 |
| `preferred_skills` | 0.10 |
| `semantic_similarity` | 0.05 |

LLM evaluation contributes to **explainability** `requirement_scores` (and strengths/gaps) when available. It is **not** a separate hybrid scoring weight and does not alter component score math.

## UploadedDocument

| Field | Type | Required | Validation |
|-------|------|----------|------------|
| `document_id` | string | yes | Auto-generated UUID |
| `candidate_id` | string | yes | FK to Candidate |
| `original_filename` | string | yes | Sanitized; never used as storage path |
| `storage_path` | string | yes | Server-generated safe path |
| `mime_type` | string | yes | Validated against allowed types |
| `size_bytes` | int | yes | <= MAX_UPLOAD_SIZE_MB |
| `extraction_status` | enum | yes | `pending`, `extracted`, `failed` |
| `raw_text` | string | no | Populated after text extraction |

## SkillAlias

| Field | Type | Required | Validation |
|-------|------|----------|------------|
| `alias` | string | yes | Case-insensitive lookup key |
| `canonical` | string | yes | Canonical skill name |

Stored in a static JSON file. No LLM-based normalization.

## Resolved Ambiguities

| Ambiguity | Resolution |
|-----------|------------|
| Score scale (0–10 vs 0–100) | **0–100** for all scores |
| Match workflow (sync vs async) | **Synchronous completion** inside `POST /matches` (HTTP 202); clients may still poll `GET` until `completed` |
| Extraction split (rules vs LLM) | **Rules** for contact/sections; **LLM** for semantic fields |
| JD input format | **Both** text field and optional file upload |
| Skill normalization source | **Static alias map** (JSON file) |
| Embedding text representation | JD: title + required_skills + responsibilities; Candidate: skills + projects + recent experience |
| LLM unavailable | Pipeline completes with rules + embeddings; LLM explainability omitted; embedding failures omit semantic weight (renormalize) |
| Candidate identity | **One resume = one candidate** for MVP |
| LangChain usage | **Required** — sole LLM path (`LangChainOllamaProvider` → ChatOllama → local Ollama) |
| LlamaIndex usage | **Required** for semantic embeddings (`EMBEDDING_BACKEND=llamaindex`; `fake` in tests) |
| pyresparser / open-resume | `OpenResumeParser` + field compat; optional upstream `pyresparser` if installed |
| Direct Ollama HTTP client | **Removed** — models still run in Ollama, invoked only via LangChain |

## Persistence Notes (MVP)

Domain data is stored on the **filesystem under `UPLOAD_DIR`** (JSON metadata for jobs, candidates, and match explanations). Postgres is used for scaffolding/health (SQLAlchemy/Alembic) and is not the primary store for resumes/jobs/matches in the MVP.
