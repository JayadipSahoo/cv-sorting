from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any


def write_json(path: Path, payload: dict[str, Any]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def write_comparison_csv(path: Path, rows: list[dict[str, Any]]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return path
    fieldnames: list[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: _csv_value(row.get(key)) for key in fieldnames})
    return path


def _csv_value(value: Any) -> str:
    if value is None:
        return "unavailable"
    if isinstance(value, float):
        return f"{value:.6f}"
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def flatten_run_rows(runs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for run in runs:
        row = {
            "run_id": run.get("run_id"),
            "mode": run.get("mode"),
            "model": run.get("model"),
            "candidate_prompt": run.get("candidate_prompt"),
            "resume_prompt": run.get("resume_prompt"),
            "job_prompt": run.get("job_prompt"),
            "ranking_map": (run.get("ranking") or {}).get("map"),
            "ranking_ndcg": (run.get("ranking") or {}).get("ndcg"),
            "ranking_status": (run.get("ranking") or {}).get("status"),
            "extraction_quality_mean": (run.get("extraction") or {}).get("quality_mean"),
            "extraction_status": (run.get("extraction") or {}).get("status"),
            "latency_ms_mean": (run.get("latency") or {}).get("latency_ms_mean"),
            "latency_status": (run.get("latency") or {}).get("status"),
            "max_rss": (run.get("resources") or {}).get("max_rss_kb"),
            "resources_status": (run.get("resources") or {}).get("status"),
            "robustness_pass_rate": (run.get("robustness") or {}).get("pass_rate"),
            "robustness_status": (run.get("robustness") or {}).get("status"),
            "notes": "; ".join(run.get("notes") or []),
        }
        rows.append(row)
    return rows
