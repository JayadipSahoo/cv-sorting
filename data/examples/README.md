# Demo Dataset

Deterministic corpus for the recruiter demo (Phase 15).

| Path | Purpose |
|------|---------|
| `manifest.json` | Candidate intents + qualitative expectations (not scores) |
| `job_backend.txt` | Pasteable Backend Engineer JD |
| `resumes/*.pdf` | Six text-based resume PDFs |

## Regenerate

```bash
cd backend && python ../scripts/generate_example_resumes.py
```

## Rules

- PDFs are generated from fixed strings in `scripts/generate_example_resumes.py`.
- Do not treat `manifest.json` intended_fit as a production label store for the API.
- Live ranks/scores always come from running the app.
