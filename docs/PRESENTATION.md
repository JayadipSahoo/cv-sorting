# Presentation Deck — CV Sorting using LLMs

Use as speaker notes / slide copy. Target: ~10–12 minutes + live demo.

---

## Slide 1 — Title
**CV Sorting using LLMs**  
Automated ranking of resumes against job requirements  
Local, explainable, measurable

---

## Slide 2 — Problem
- Recruiters drown in resumes; keyword ATS misses semantic fit
- Cloud LLMs raise privacy concerns for candidate PII
- Opaque “AI scores” without evidence erode trust

**Goal:** Rank candidates for a JD with local LLMs + transparent evidence.

---

## Slide 3 — Approach overview
```text
Parse → Structure → Normalize → Match signals → Hybrid score → Rank → Explain
```
Signals: rules · embeddings · LLM requirement evaluation  
Score scale: **0–100** · Configurable weights

---

## Slide 4 — Why not “LLM-only”?
- Deterministic hybrid core stays testable without Ollama
- Fail-soft when embeddings/LLM unavailable
- Evidence must cite employer / role / project — no fabrication

---

## Slide 5 — Stack (brief mapping)
| Brief | Ours |
|-------|------|
| Resume Matcher | This product (API + UI) |
| Ollama / Llama | Local model host |
| LangChain | **Only** LLM orchestrator → ChatOllama |
| LlamaIndex | Semantic embeddings |
| pyresparser / open-resume | OpenResumeParser (+ pyresparser if installed) |

---

## Slide 6 — Pipeline detail
1. Upload resumes (PDF/DOCX) + JD (text/file)  
2. Extract structured Resume / JobDescription  
3. Normalize skills (alias map)  
4. Score components + semantic similarity + LLM eval  
5. Rank + show strengths / gaps / evidence in UI  

---

## Slide 7 — Recruiter UI
- Save JD → upload many resumes → Start matching  
- Ranked table + recommendation band  
- Filters: min score, skill (e.g. Kafka)  
- Detail: component weights + requirement evidence  

---

## Slide 8 — Evaluation method
- Labeled set + Precision / Recall / MAP / NDCG  
- Baselines: keyword · embedding · LLM · **hybrid**  
- Never invent metrics when models are offline  

---

## Slide 9 — Results (measured)
From `demo_keyword_vs_hybrid.json`:

| | Keyword | Hybrid |
|--|---------|--------|
| MAP | **0.892** | **0.933** |
| NDCG | — | **0.984** |

Demo ordering: **Priya → … → Sam** matches design intent.

---

## Slide 10 — Demo script (live)
1. Paste `data/examples/job_backend.txt` → Save job  
2. Upload 6 PDFs from `data/examples/resumes/`  
3. Start matching → show ranks  
4. Open Priya → evidence  
5. Filter Kafka → Sam disappears  
6. Optional: show eval JSON MAP slide  

---

## Slide 11 — Highlights vs keyword ATS
- Semantic / adjacent skills (e.g. Pulsar ≈ Kafka-ish) can surface  
- Experience, projects, education in the score  
- Human-readable evidence, not black-box rank  

---

## Slide 12 — Closing
- Local Ollama · Docker one-command demo  
- Hybrid + grounded LLM explanations  
- Measured MAP improvement over keywords  

**Q&A**

---

## Backup answers
- **LangChain?** Required — all LLM calls go through LangChain → Ollama.  
- **Scores not 100?** Strong Match ≥ 80; Priya ~78 = Moderate is expected.  
- **LLM errors in logs?** Evidence validation; ranking still completes with rules.
