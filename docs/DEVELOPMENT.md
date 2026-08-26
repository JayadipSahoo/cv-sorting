# Local Development Guide

## Prerequisites

| Tool | Version | Purpose |
|------|---------|---------|
| Python | 3.11+ | Backend runtime |
| Node.js | 20+ | Frontend build |
| PostgreSQL | 15+ | Application database |
| Ollama | latest | Local LLM inference (optional for early phases) |
| Docker | latest | Recommended packaging (`docker compose`) |

## Docker (clean machine)

```bash
cp .env.example .env
docker compose up --build -d
./scripts/pull_ollama_model.sh
```

- UI: http://localhost:8080
- API: http://localhost:8000/api/v1/health

See root [README.md](../README.md) and [TROUBLESHOOTING.md](TROUBLESHOOTING.md).

## Initial Setup (local)

### 1. Clone and configure environment

```bash
cp .env.example .env
# Edit .env with your local values
```

### 2. Backend setup (Phase 1+)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
alembic upgrade head
```

### 3. Frontend setup (Phase 1+)

```bash
cd frontend
npm install
```

### 4. Start PostgreSQL

Local install or Docker:

```bash
docker run -d --name cv-sorting-db \
  -e POSTGRES_USER=cvsorting \
  -e POSTGRES_PASSWORD=cvsorting \
  -e POSTGRES_DB=cvsorting \
  -p 5432:5432 \
  postgres:15
```

### 5. Start Ollama (Phase 7+, optional before then)

```bash
ollama serve
ollama pull llama3.2   # or configured model
```

## Running the Application

### Backend

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

Health check: `curl http://localhost:8000/api/v1/health`

### Frontend

```bash
cd frontend
npm run dev
```

Open: `http://localhost:5173`

## Running Tests

```bash
# All tests (no Ollama required)
cd backend
pytest tests -m "not ollama"

# With coverage
pytest tests -m "not ollama" --cov=app

# Ollama integration tests (requires local Ollama)
pytest tests -m ollama
```

## Project Structure

See `ARCHITECTURE.md` for the system design. Key directories:

| Path | Purpose |
|------|---------|
| `backend/app/domain/` | Pure Pydantic models, no I/O |
| `backend/app/services/` | Business logic orchestration |
| `backend/app/providers/` | LLM, embedding, storage abstractions |
| `backend/app/api/v1/` | FastAPI route handlers |
| `backend/tests/` | Unit and integration tests |
| `frontend/src/` | React application |
| `data/uploads/` | Runtime upload storage (gitignored) |
| `data/examples/` | Demo dataset (Phase 12) |
| `docs/` | Project documentation |

## Development Workflow

1. Work on exactly one roadmap phase at a time (see `ROADMAP.md`)
2. Read `CURSOR_RULES.md` before making changes
3. Add/update tests with every implementation change
4. Run tests before marking a phase complete
5. Update relevant documentation when behavior changes

## Common Issues

| Problem | Solution |
|---------|----------|
| Database connection refused | Ensure PostgreSQL is running and `DATABASE_URL` in `.env` is correct |
| Ollama connection failed | Start Ollama with `ollama serve`; check `OLLAMA_BASE_URL` |
| Upload directory missing | Created automatically on first upload; or `mkdir -p data/uploads` |
| Port already in use | Change port in uvicorn command or Vite config |

## Environment Variables

See `docs/CONFIGURATION.md` for the full list. Minimum for local development:

```bash
DATABASE_URL=postgresql://cvsorting:cvsorting@localhost:5432/cvsorting
UPLOAD_DIR=./data/uploads
LOG_LEVEL=INFO
```

LLM and embedding variables are needed from Phase 6–7 onward.
