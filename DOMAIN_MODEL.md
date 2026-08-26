# Domain Model

## Resume

```json
{
  "candidate_id": "C001",
  "name": "Candidate Name",
  "contact": {
    "email": "...",
    "phone": "..."
  },
  "skills": ["Java", "Spring Boot"],
  "experience": [
    {
      "company": "...",
      "role": "...",
      "years": 3,
      "skills": ["Java", "Kafka"],
      "responsibilities": ["..."]
    }
  ],
  "education": [
    {
      "degree": "B.Tech",
      "field": "Computer Science",
      "institution": "..."
    }
  ],
  "projects": [
    {
      "name": "...",
      "description": "...",
      "technologies": ["Java", "Kafka"]
    }
  ],
  "certifications": []
}
```

## Job Description

```json
{
  "job_id": "JOB001",
  "title": "Backend Engineer",
  "required_skills": ["Java", "Spring Boot", "Kafka"],
  "preferred_skills": ["Docker", "AWS"],
  "responsibilities": ["..."],
  "experience_required_years": 3,
  "education_requirements": ["Computer Science"],
  "keywords": ["..."]
}
```

## Match Result

```json
{
  "candidate_id": "C001",
  "job_id": "JOB001",
  "overall_score": 91,
  "requirement_scores": [
    {
      "requirement": "Java",
      "score": 10,
      "evidence": "..."
    }
  ],
  "strengths": ["..."],
  "gaps": ["..."],
  "recommendation": "Strong Match"
}
```

## Domain Rules

- Required and preferred skills must remain separate.
- Skill aliases should be normalized conservatively.
- Evidence must originate from the candidate data; do not invent evidence.
- Missing information is not the same as negative evidence.
- LLM-generated scores must be schema validated.
- Final score must be reproducible from stored component scores and configured weights.
