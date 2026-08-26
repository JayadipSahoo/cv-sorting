# Demo Script

Exact steps and **expected behavior** for the capstone demo.  
All rankings and scores must come from a **live run** of the application. Do not hard-code production results into the UI or API.

## Goal

Show end-to-end ranking for one Backend Engineer JD and **six** sample resumes, then compare hybrid scoring to keyword matching with measured evaluation artifacts.

---

## Deterministic demo dataset

| Asset | Path |
|-------|------|
| Manifest | `data/examples/manifest.json` |
| Job description | `data/examples/job_backend.txt` |
| Resumes (6 PDFs) | `data/examples/resumes/` |
| Eval comparison artifact | `data/evaluation/results/demo_keyword_vs_hybrid.json` |

| # | File | Intended fit (design intent) |
|---|------|------------------------------|
| 1 | `01_priya_sharma.pdf` | Strong — Java, Spring Boot, Kafka, Docker |
| 2 | `02_marcus_chen.pdf` | Solid — Java/Spring, missing Kafka |
| 3 | `03_elena_rossi.pdf` | Marginal — Python/Django backend |
| 4 | `04_jordan_lee.pdf` | Semantic-adjacent — JVM/Pulsar |
| 5 | `05_sam_ortiz.pdf` | Irrelevant — designer |
| 6 | `06_aisha_khan.pdf` | Strong-partial — Java, Kafka, AWS; no Spring Boot |

Regenerate PDFs (deterministic text → PDF):

```bash
cd backend && python ../scripts/generate_example_resumes.py
```

**Qualitative expectations only** (not fixed scores):

- Top of list should include **Priya Sharma** (best keyword + hybrid fit).
- Bottom should include **Sam Ortiz**.
- Filter `Kafka` should keep Priya / Aisha and hide Sam.

---

## Prerequisites

### Option A — Docker (preferred for clean machines)

```bash
cp .env.example .env
docker compose up --build -d
./scripts/pull_ollama_model.sh
curl -s http://localhost:8000/api/v1/health
```

- UI: http://localhost:8080  
- Expect health JSON with `"status":"healthy"` and `"database":"connected"` (wait if still starting).

### Option B — Local

Follow [DEVELOPMENT.md](DEVELOPMENT.md). UI: http://localhost:5173 · API: http://localhost:8000.

---

## Demo flow (exact steps)

### 1. Upload one JD

1. Open the recruiter UI.
2. Confirm brand **CV Sorting** and sections **1. Job description**, **2. Upload resumes**, **3. Ranked candidates**.
3. Title: `Backend Engineer` (or leave default).
4. Paste the full contents of `data/examples/job_backend.txt` into Description.
5. Click **Save job**.

**Expected behavior**

- Banner: `Job saved: <job_id>` (e.g. UUID-style id).
- Inline meta shows active job id + title.
- No crash; required vs preferred skills remain separate in backend extraction (Docker/AWS preferred, Java/Spring Boot/Kafka required).

---

### 2. Upload 5+ resumes

1. Under **2. Upload resumes**, choose all six PDFs in `data/examples/resumes/` (multi-select).
2. Wait for upload to finish.

**Expected behavior**

- Banner: `Uploaded 6 resume(s)` (or incremental uploads totaling 6).
- List shows each filename with a `candidate_id` and status such as `uploaded` / `partially_structured`.
- Corrupt/empty files would fail individually without crashing the app (not used in this demo set).

---

### 3. Start analysis

1. Ensure a job is saved and ≥1 resume is listed.
2. Click **Start matching**.

**Expected behavior**

- Buttons disable while work runs.
- Request `POST /api/v1/matches` succeeds (202/200-style create); UI begins polling.

---

### 4. Show processing stages

1. Watch section **3. Ranked candidates** during the run.

**Expected behavior**

- Primary button label becomes **Matching…** (or equivalent processing state).
- Status region shows **Processing match** (optional progress `completed/total` if the API provides it).
- On completion, banner like `Match <match_id> complete`.
- If Ollama is slow/unavailable, some LLM explanation fields may be thinner, but hybrid ranking should still complete (rules + embeddings; components renormalize when missing).

---

### 5. Show ranking

1. Inspect the ranked table: Rank, Candidate, Score, Recommendation.

**Expected behavior**

- Six rows (unless a resume failed structuring entirely).
- Scores are integers **0–100**.
- Recommendations are one of: Strong / Moderate / Weak / Poor Match.
- **Priya** appears near the top; **Sam** near the bottom (live scores may vary slightly with model/embeddings).
- Tie-break is deterministic by `candidate_id` when scores equal.

---

### 6. Open top candidate

1. Click the top row (expected: Priya Sharma).

**Expected behavior**

- Detail panel opens with name, id, overall score, recommendation, rank.
- **Close** dismisses the panel.

---

### 7. Show evidence and gaps

1. In the detail panel, scroll **Score breakdown**, **Requirements & evidence**, **Strengths**, **Gaps**.

**Expected behavior**

- Breakdown lists components (required skills, experience, projects, education, preferred, semantic) with raw/weight/weighted values for included components.
- Evidence lines cite candidate facts (company/role/project), not invented employers.
- Missing preferred skills (e.g. AWS if absent) appear as gaps / `missing_data`, not fabricated zeros.
- No evidence that cannot be traced to the resume.

---

### 8. Apply a skill filter

1. In filters, set **Filter by skill / name** to `Kafka`.
2. Optionally raise **Min score** (e.g. `50`) to show score cutoff.

**Expected behavior**

- Table updates client-side without a new match run.
- With `Kafka`, Sam (and typically Elena) drop out; Priya and Aisha remain.
- Clearing the filter restores the full ranked list.
- Min score hides rows below the threshold.

---

### 9. Explain the scoring methodology

Speak to the live breakdown; use these **default weights** (also in `manifest.json` / config):

| Component | Default weight |
|-----------|----------------|
| Required skills | 35% |
| Experience | 25% |
| Projects | 15% |
| Education | 10% |
| Preferred skills | 10% |
| Semantic similarity | 5% |

**Points to make**

1. Overall score = sum of **included** weighted components (0–100), renormalized if a component is missing.
2. **LLM does not set final rank** — it contributes requirement-level evidence for explainability.
3. Skill normalization maps aliases (e.g. JS → JavaScript) without false equivalences (React ≠ React Native).
4. Evidence must ground in candidate data; hallucinated evidence is rejected.
5. Ranking sorts by overall score desc, then `candidate_id` asc.

---

### 10. Show evaluation comparison against keyword matching

Run (offline, reproducible, no invented numbers):

```bash
./scripts/run_demo_eval.sh
# or:
cd backend && python ../scripts/run_evaluation.py --systems keyword,hybrid --experiment-id demo_keyword_vs_hybrid
```

Open `data/evaluation/results/demo_keyword_vs_hybrid.json` (or the script stdout).

**Expected behavior (measured offline on `eval_v1`; regenerate if you re-run)**

| System | MAP (example measured) | NDCG (example measured) |
|--------|------------------------|-------------------------|
| Keyword | ~0.89 | ~0.98 |
| Hybrid | ~0.93 | ~0.98 |

Demo narrative:

- Keyword overlap is strong on exact skill matches but weaker on adjacent stacks.
- Hybrid adds experience/projects/education/semantic signal and improves MAP on the labeled set.
- If a metric is `null` / unavailable, say so — **do not invent** a value.

Optional live contrast: note Jordan (Pulsar/JVM) may look weaker to pure keywords than to embeddings/hybrid.

---

## Timing guide (~10–12 minutes)

| Minute | Beat |
|--------|------|
| 0–1 | Start stack + health check |
| 1–3 | JD + uploads |
| 3–5 | Match + processing + ranking |
| 5–7 | Top candidate evidence/gaps |
| 7–8 | Skill / min-score filter |
| 8–10 | Scoring methodology |
| 10–12 | Keyword vs hybrid evaluation artifact |

---

## Failure / fallback talking points

| Issue | What to do |
|-------|------------|
| Ollama not ready | Ranking still runs; mention LLM explanations may be limited |
| Upload rejected | Confirm PDF/DOCX and size ≤ 10 MB |
| Empty/scanned PDF | System returns `EMPTY_DOCUMENT` — demo set is text PDFs |
| Scores differ from a previous rehearsal | Expected — cite live UI, not a screenshot of old numbers |

---

## Demo rules

1. Use **live** application output for ranks and scores.
2. Do **not** hard-code fake rankings into the product.
3. Evaluation numbers must come from saved artifacts or a fresh `run_evaluation.py` run.
4. Prefer qualitative claims from `manifest.json` when discussing “who should win.”
