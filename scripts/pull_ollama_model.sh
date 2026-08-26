#!/usr/bin/env bash
# Pull the configured Ollama model into the running compose stack.
set -euo pipefail

MODEL="${LLM_MODEL:-llama3.2}"

echo "Pulling Ollama model: ${MODEL}"
docker compose exec ollama ollama pull "${MODEL}"
echo "Done. Models available:"
docker compose exec ollama ollama list
