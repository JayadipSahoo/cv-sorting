# API Contract

Initial API surface for the CV Sorting application. All endpoints are prefixed with `/api/v1`.

Base URL (local): `http://localhost:8000/api/v1`

## Health

### GET /health

Returns application health status.

**Response 200:**

```json
{
  "status": "healthy",
  "version": "0.1.0",
  "database": "connected"
}
```

---

## Resumes

### POST /resumes/upload

Upload one or more candidate resumes.

**Request:** `multipart/form-data`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| files | file[] | yes | PDF or DOCX files |

**Response 201:**

```json
{
  "candidates": [
    {
      "candidate_id": "C001",
      "filename": "john_doe.pdf",
      "status": "uploaded"
    }
  ]
}
```

**Errors:**

| Status | Condition |
|--------|-----------|
| 400 | Invalid file type, empty file, or file too large |
| 413 | File exceeds size limit |
| 422 | No files provided |

---

## Jobs

### POST /jobs

Create a job description from text or file upload.

**Request:** `application/json` or `multipart/form-data`

JSON body:

```json
{
  "title": "Backend Engineer",
  "text": "We are looking for a backend engineer with Java, Spring Boot..."
}
```

Or multipart with optional `file` (PDF/DOCX/TXT) and optional `title`.

**Response 201:**

```json
{
  "job_id": "JOB001",
  "title": "Backend Engineer",
  "status": "created"
}
```

### DELETE /jobs/{job_id}

Delete stored job description metadata. **204** on success; **404** if missing.

---

## Matches

### POST /matches

Start a matching run for a job against uploaded candidates.

Matching completes **synchronously** inside this request (demo-friendly). The endpoint still returns **202** so clients can keep a poll-compatible flow. The response `status` is typically `completed` when the body is returned; `GET /matches/{match_id}` remains valid for clients that poll.

**Request:**

```json
{
  "job_id": "JOB001",
  "candidate_ids": ["C001", "C002", "C003"]
}
```

**Response 202:**

```json
{
  "match_id": "M001",
  "status": "completed",
  "job_id": "JOB001",
  "candidate_count": 3
}
```

### GET /matches/{match_id}

Get match run status and ranked results.

**Response 200 (processing):**

```json
{
  "match_id": "M001",
  "status": "processing",
  "progress": {
    "completed": 2,
    "total": 3
  }
}
```

**Response 200 (completed):**

```json
{
  "match_id": "M001",
  "status": "completed",
  "job_id": "JOB001",
  "results": [
    {
      "candidate_id": "C001",
      "name": "Jane Doe",
      "overall_score": 91,
      "recommendation": "Strong Match",
      "rank": 1
    },
    {
      "candidate_id": "C002",
      "name": "John Smith",
      "overall_score": 72,
      "recommendation": "Moderate Match",
      "rank": 2
    }
  ]
}
```

**Errors:**

| Status | Condition |
|--------|-----------|
| 404 | Match not found |

---

## Candidates

### GET /candidates/{candidate_id}

Get full candidate detail including structured resume and match scores.

**Query parameters:**

| Param | Type | Required | Description |
|-------|------|----------|-------------|
| match_id | string | no | Include match-specific scores and evidence |

**Response 200:**

```json
{
  "candidate_id": "C001",
  "name": "Jane Doe",
  "contact": {
    "email": "jane@example.com",
    "phone": "+1-555-0100"
  },
  "skills": ["Java", "Spring Boot", "Kafka"],
  "experience": [
    {
      "company": "Acme Corp",
      "role": "Senior Backend Engineer",
      "years": 4,
      "skills": ["Java", "Kafka"],
      "responsibilities": ["Built event-driven microservices"]
    }
  ],
  "education": [
    {
      "degree": "B.Tech",
      "field": "Computer Science",
      "institution": "State University"
    }
  ],
  "projects": [
    {
      "name": "Order Processing System",
      "description": "Kafka-based event pipeline",
      "technologies": ["Java", "Kafka", "Spring Boot"]
    }
  ],
  "certifications": [],
  "match_result": {
    "overall_score": 91,
    "requirement_scores": [
      {
        "requirement": "Java",
        "score": 95,
        "evidence": "4 years Java experience at Acme Corp; used in Order Processing System",
        "source": "rule"
      }
    ],
    "component_scores": [
      {
        "component": "required_skills",
        "raw_score": 90,
        "weight": 0.35,
        "weighted_score": 31.5
      }
    ],
    "strengths": ["Strong Java experience", "Kafka project experience"],
    "gaps": ["No Docker experience listed"],
    "recommendation": "Strong Match"
  }
}
```

**Errors:**

| Status | Condition |
|--------|-----------|
| 404 | Candidate not found |

### DELETE /candidates/{candidate_id}

Delete candidate metadata and the original upload file when present (privacy / retention). **204** on success; **404** if missing. Does not cascade-delete historical match explanation files.

---

## Conventions

### IDs

- `candidate_id`: `C` prefix + zero-padded number (e.g. `C001`)
- `job_id`: `JOB` prefix + zero-padded number (e.g. `JOB001`)
- `match_id`: `M` prefix + zero-padded number (e.g. `M001`)

### Score scale

All scores use a **0–100** scale:

- Requirement scores: 0–100 per requirement
- Component scores: 0–100 per scoring component
- Overall score: weighted sum of component scores (0–100)

### Async-compatible match workflow

1. Client uploads resumes → receives `candidate_id`s
2. Client creates job (JSON text or multipart file) → receives `job_id`
3. Client starts match → receives `match_id` (often already `completed`)
4. Client may poll `GET /matches/{match_id}` until `status: completed` (or use the POST response directly)
5. Client fetches candidate details for score breakdown
6. Client may `DELETE /candidates/{id}` or `DELETE /jobs/{id}` to remove stored PII / job metadata

### Error response format

```json
{
  "detail": "Human-readable error message",
  "code": "FILE_TOO_LARGE"
}
```
