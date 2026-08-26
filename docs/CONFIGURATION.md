# Configuration

All configuration is loaded from environment variables. See `.env.example` for defaults.

## Application

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_NAME` | `cv-sorting` | Application name for logging |
| `APP_VERSION` | `0.1.0` | Version string returned by health endpoint |
| `LOG_LEVEL` | `INFO` | Logging level (DEBUG, INFO, WARNING, ERROR) |
| `ENVIRONMENT` | `development` | Environment name (development, test, production) |

## Database

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | — | PostgreSQL connection string (required) |

Example: `postgresql://cvsorting:cvsorting@localhost:5432/cvsorting`

## File Upload

| Variable | Default | Description |
|----------|---------|-------------|
| `UPLOAD_DIR` | `./data/uploads` | Directory for uploaded documents |
| `MAX_UPLOAD_SIZE_MB` | `10` | Maximum file size in megabytes |
| `ALLOWED_EXTENSIONS` | `pdf,docx` | Comma-separated allowed file extensions |

## LLM (LangChain → Ollama)

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama base URL used by LangChain ChatOllama |
| `LLM_MODEL` | `llama3.2` | Model name pulled in Ollama |
| `LLM_TIMEOUT_SECONDS` | `120` | Request timeout for LLM calls |
| `LLM_MAX_RETRIES` | `2` | Max retries on malformed output |
| `LLM_TEMPERATURE` | `0.1` | Generation temperature (low for structured output) |

All LLM traffic uses **LangChain** (`langchain-ollama`). There is no direct Ollama HTTP provider.

## Embeddings (LlamaIndex)

| Variable | Default | Description |
|----------|---------|-------------|
| `EMBEDDING_BACKEND` | `llamaindex` | `llamaindex` (production) or `fake` (tests/CI) |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | HuggingFace model used via LlamaIndex |
| `EMBEDDING_DEVICE` | `cpu` | Device for embedding computation |
| `EMBEDDING_CACHE_ENABLED` | `true` | Cache embeddings on disk under `{UPLOAD_DIR}/embedding_cache` |

## Matching

| Variable | Default | Description |
|----------|---------|-------------|
| `MATCH_USE_LLM` | `true` | Best-effort LLM requirement evaluation during match (explainability). Set `false` for offline/CI. |

## Scoring (Phase 8+)

| Variable | Default | Description |
|----------|---------|-------------|
| `SCORING_WEIGHT_REQUIRED_SKILLS` | `0.35` | Weight for required skill match |
| `SCORING_WEIGHT_EXPERIENCE` | `0.25` | Weight for experience match |
| `SCORING_WEIGHT_PROJECTS` | `0.15` | Weight for project relevance |
| `SCORING_WEIGHT_EDUCATION` | `0.10` | Weight for education match |
| `SCORING_WEIGHT_PREFERRED_SKILLS` | `0.10` | Weight for preferred skill match |
| `SCORING_WEIGHT_SEMANTIC` | `0.05` | Weight for embedding similarity |

Weights must sum to 1.0. When a component is unavailable (e.g. embeddings fail), remaining weights are renormalized proportionally. LLM evaluation is not a scoring weight.

## Skill Normalization (Phase 5+)

| Variable | Default | Description |
|----------|---------|-------------|
| `SKILL_ALIASES_PATH` | `./backend/app/data/skill_aliases.json` | Path to skill alias mapping file |

## Extraction (Phase 3–4+)

| Variable | Default | Description |
|----------|---------|-------------|
| `EXTRACTION_USE_LLM` | `true` | Enable LLM for semantic field extraction |
| `PROMPTS_DIR` | `./backend/app/prompts` | Directory for versioned prompt templates |
| `MAX_EXTRACTION_CHARS` | `50000` | Truncate resume/JD text before LLM calls |
| `PERSIST_EXTRACTED_TEXT` | `false` | If true, store raw extracted text in `.meta.json` (PII risk) |

## CORS (Phase 10+)

| Variable | Default | Description |
|----------|---------|-------------|
| `CORS_ORIGINS` | `http://localhost:5173` | Comma-separated allowed frontend origins |

## Configuration Loading

Configuration is loaded once at startup via Pydantic Settings (`backend/app/config.py` in Phase 1). All services receive config through dependency injection, not direct environment access.

## Secrets

No secrets are committed to the repository. Database credentials and API keys (if any external service is added later) must be set via `.env` locally or via deployment environment variables.
