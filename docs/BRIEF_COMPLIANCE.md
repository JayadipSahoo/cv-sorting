# Brief compliance mapping

How this repository maps to the “CV Sorting using LLMs” assignment brief.

## Required models / frameworks

| Brief item | Status | Implementation |
|------------|--------|----------------|
| Resume Matcher | Met | This application (FastAPI + React ranking product) |
| Llama / LlamaIndex | Met | Ollama hosts Llama/Gemma; **LlamaIndex** embeds for semantic matching |
| LangChain | Met | **Sole** LLM path: LangChain `ChatOllama` → local Ollama |
| pyresparser / open-resume | Met | `OpenResumeParser` (PDF/DOCX) + pyresparser when installed; field compat heuristics |
| Smaller LLMs via Ollama | Met | Compose `ollama` service; `LLM_MODEL` (e.g. `llama3.2`) |

There is **no** direct Ollama HTTP client in the app. All chat completions go through LangChain.

## Step checklist

1. Project setup — Ollama + LangChain + LlamaIndex + Docker  
2. Parsing — OpenResume / pyresparser-compat → structured objects  
3. Matching — LangChain prompts + LlamaIndex similarity + hybrid rank  
4. UI — dashboard, evidence, filters, re-run  

## Evaluation deliverables

| Deliverable | Location |
|-------------|----------|
| Report | [CAPSTONE_REPORT.md](../CAPSTONE_REPORT.md) |
| Presentation | [PRESENTATION.md](PRESENTATION.md) |
| Metrics runner | `scripts/run_evaluation.py` |
| Demo eval artifact | `data/evaluation/results/demo_keyword_vs_hybrid.json` |
| Sample dataset | `data/examples/` |
| Code + Docker | repo root + `docker-compose.yml` |
