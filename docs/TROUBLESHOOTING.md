# Troubleshooting

## Docker Compose

### Docker daemon not running
- Start Docker Desktop (or the Docker Engine service), then retry `docker compose up --build`

### `database disconnected` / health 503
- Wait for Postgres healthcheck: `docker compose ps`
- Check backend logs: `docker compose logs backend`
- Confirm `DATABASE_URL` uses host `db` inside Compose (not `localhost`)

### Backend cannot reach Ollama
- URL inside Compose must be `http://ollama:11434`
- Pull a model: `./scripts/pull_ollama_model.sh` or `docker compose exec ollama ollama pull llama3.2`
- First model pull can take several minutes and needs disk + network

### Frontend loads but API calls fail
- Open UI at `http://localhost:8080` (nginx proxies `/api` to backend)
- Direct API: `http://localhost:8000/api/v1/health`
- CORS: set `CORS_ORIGINS` to include the UI origin

### Upload rejected
- Only `.pdf` / `.docx`
- Default max size 10 MB (`MAX_UPLOAD_SIZE_MB`)
- Empty or corrupt files return validation / extraction errors (not crashes)

### Image-only / scanned PDF
- No OCR in MVP — textless PDFs fail with `EMPTY_DOCUMENT`
- Prefer text-based PDFs/DOCX for demos

### Build is slow / OOM
- Backend image installs `sentence-transformers` (large)
- Give Docker ≥ 4 GB RAM; first build downloads models/wheels

### Port already in use
- Change host ports in `docker-compose.yml` (`8080`, `8000`, `5432`, `11434`)

## Local (non-Docker) development

### `pip install` fails on macOS
- Use Python 3.11+ and a fresh venv
- Install Xcode CLT if compiling native wheels fails

### Frontend proxy 502
- Start backend on `:8000` before Vite; Vite proxies `/api` → `localhost:8000`

### Alembic / SQLite vs Postgres
- Default `.env.example` uses Postgres
- Tests may use SQLite via fixtures; do not mix URLs accidentally

### Evaluation scripts
- Offline: `python scripts/run_evaluation.py` (from `backend/` with venv)
- Artifacts: `data/evaluation/results/`
- If LLM metrics are `unavailable`, Ollama/models are missing — that is expected, not invented

## Logging and privacy
- Structured logs redact common PII field names
- Raw extracted text is not persisted by default (`PERSIST_EXTRACTED_TEXT=false`)
