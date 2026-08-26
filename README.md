# CV Sorting using LLMs

Capstone app that ranks candidate resumes against a job description with hybrid scoring, evidence, and a recruiter UI.

## Architecture

```text
Documents → Parsing → Structured extraction → Skill normalization
        → Embeddings + rules + local LLM evaluation
        → Hybrid scoring → Ranking → Explainability → React UI
```

The LLM is orchestrated with **LangChain** against a local **Ollama** model. Semantic similarity uses **LlamaIndex**. Rules and hybrid weights remain deterministic and testable when Ollama is down.

Services (Docker Compose):

| Service | Role | Port |
|---------|------|------|
| frontend | React UI (nginx) | 8080 |
| backend | FastAPI API | 8000 |
| db | PostgreSQL 15 | 5432 |
| ollama | Local LLM | 11434 |

More detail: [ARCHITECTURE.md](ARCHITECTURE.md), [docs/DOMAIN_SCHEMAS.md](docs/DOMAIN_SCHEMAS.md).

## Quick start (Docker)

Requires Docker Desktop / Engine with Compose v2.

```bash
cp .env.example .env
docker compose up --build -d
./scripts/pull_ollama_model.sh   # pulls LLM_MODEL (default llama3.2)
```

- UI: http://localhost:8080  
- API health: http://localhost:8000/api/v1/health  
- Stop: `docker compose down`

Fresh-machine checklist: Compose build → pull model → open UI → run [docs/DEMO.md](docs/DEMO.md).

## Local development setup

See [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md). Summary:

```bash
cp .env.example .env

# backend
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload --port 8000

# frontend (separate terminal)
cd frontend && npm install && npm run dev
```

Postgres and Ollama must be reachable at the URLs in `.env`.

## Usage

1. Paste or enter a job description → **Save job**.
2. Upload multiple PDF/DOCX resumes.
3. **Start matching** (or **Re-run**).
4. Inspect ranked candidates, score breakdown, and evidence.
5. Filter by minimum score / skills.

Demo assets: `data/examples/` (see `manifest.json`) · full script: [docs/DEMO.md](docs/DEMO.md).

Keyword vs hybrid (measured):

```bash
./scripts/run_demo_eval.sh
```

## API overview

Base path: `/api/v1`

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/health` | Health + DB status |
| POST | `/resumes/upload` | Multipart resume upload |
| POST | `/jobs` | Create job (JSON or multipart) |
| POST | `/matches` | Start match for job + candidates |
| GET | `/matches/{id}` | Match status + ranked results |
| GET | `/candidates/{id}` | Candidate detail (+ optional `match_id`) |
| GET | `/matches/{id}/candidates/{id}` | Match explanation |

Full contract: [docs/API.md](docs/API.md).

## Model configuration

| Variable | Default | Notes |
|----------|---------|-------|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Used by LangChain ChatOllama (`http://ollama:11434` in Compose) |
| `LLM_MODEL` | `llama3.2` | Any model available to Ollama |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Via **LlamaIndex** HuggingFace embeddings |
| `EMBEDDING_BACKEND` | `llamaindex` | `fake` for offline tests only |
| `LLM_TEMPERATURE` | `0.1` | Low for structured JSON |

**Stack:** LangChain orchestrates prompts/LLM calls; LlamaIndex provides semantic embeddings; Ollama hosts the local model. Parsing uses open-resume style PDF/DOCX extraction (+ pyresparser when installed).

Pull models: `ollama pull llama3.2` or `./scripts/pull_ollama_model.sh`.

## Prompt configuration

Versioned templates live in `backend/app/prompts/`:

- `resume_extraction_v1.txt` / `v2`
- `job_extraction_v1.txt` / `v2`
- `candidate_evaluation_v1.txt` / `v2`

Set `PROMPTS_DIR` if you relocate them. Model/prompt experiments: [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md).

## Evaluation

```bash
cd backend
python ../scripts/run_evaluation.py
python ../scripts/run_model_prompt_experiments.py
```

- Labeled set: `data/evaluation/dataset_v1.json`
- Artifacts: `data/evaluation/results/`, `data/evaluation/experiments/results/`
- Metrics are measured or reported `unavailable` — never invented

Details: [docs/EVALUATION.md](docs/EVALUATION.md).

## Troubleshooting

See [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) for Compose, Ollama, uploads, ports, and logging/PII notes.

## Documentation index

| Document | Description |
|----------|-------------|
| [CAPSTONE_REPORT.md](CAPSTONE_REPORT.md) | Capstone report (scope, architecture, metrics) |
| [docs/PRESENTATION.md](docs/PRESENTATION.md) | Presentation slide copy / speaker notes |
| [docs/BRIEF_COMPLIANCE.md](docs/BRIEF_COMPLIANCE.md) | Mapping to assignment brief (LangChain/LlamaIndex/…) |
| [ARCHITECTURE.md](ARCHITECTURE.md) | System design |
| [DOMAIN_MODEL.md](DOMAIN_MODEL.md) | Domain entities |
| [ROADMAP.md](ROADMAP.md) | Phased plan |
| [docs/API.md](docs/API.md) | REST API |
| [docs/CONFIGURATION.md](docs/CONFIGURATION.md) | Environment variables |
| [docs/TESTING.md](docs/TESTING.md) | Test strategy |
| [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) | Local workflow |
| [docs/DEMO.md](docs/DEMO.md) | Demo script |
| [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) | Common failures |
| [docs/EVALUATION.md](docs/EVALUATION.md) | Ranking evaluation |
| [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md) | Model/prompt experiments |
| [docs/SECURITY.md](docs/SECURITY.md) | Security notes |
| [docs/ACCEPTANCE_CRITERIA.md](docs/ACCEPTANCE_CRITERIA.md) | Phase exit criteria |

## Project structure

```text
cv-sorting/
├── backend/             # FastAPI app, prompts, Alembic
├── frontend/            # React + Vite UI
├── data/examples/       # Demo JD + resumes
├── data/evaluation/     # Labeled eval set + results
├── docs/                # Documentation
├── scripts/             # Eval, experiments, demo helpers
├── docker-compose.yml
└── .env.example
```

## Engineering principles

- Explainability with evidence; no fabricated claims
- Deterministic scoring where possible
- Schema-validated LLM JSON
- Local inference preferred
- Resume/JD text treated as untrusted input
- Automated tests without requiring Ollama in CI
