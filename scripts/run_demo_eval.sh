#!/usr/bin/env bash
# Run offline evaluation and print keyword vs hybrid comparison for the demo.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/backend"

EXPERIMENT_ID="${1:-demo_keyword_vs_hybrid}"

python ../scripts/run_evaluation.py \
  --systems keyword,hybrid \
  --experiment-id "${EXPERIMENT_ID}" \
  --print-summary

echo ""
echo "Artifact JSON: ${ROOT}/data/evaluation/results/${EXPERIMENT_ID}.json"
echo "Use these measured metrics in the demo — do not invent numbers."
