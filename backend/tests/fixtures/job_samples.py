NORMAL_JD_TEXT = """Backend Engineer

We are hiring a Backend Engineer to build scalable services.

Required skills:
- Java
- Spring Boot
- Kafka

Preferred skills:
- Docker
- AWS

Responsibilities:
- Design and implement REST APIs
- Build event-driven microservices

Minimum 3 years of backend development experience.

Education:
- Bachelor's degree in Computer Science or related field

Keywords: microservices, distributed systems, backend
"""

VALID_LLM_JOB_JSON = """
{
  "title": "Backend Engineer",
  "required_skills": ["Java", "Spring Boot", "Kafka"],
  "preferred_skills": ["Docker", "AWS"],
  "responsibilities": [
    "Design and implement REST APIs",
    "Build event-driven microservices"
  ],
  "experience_required_years": 3,
  "education_requirements": ["Bachelor's degree in Computer Science or related field"],
  "keywords": ["microservices", "distributed systems", "backend"]
}
"""

AMBIGUOUS_JD_TEXT = """Software Engineer

Skills: Python, FastAPI, PostgreSQL, Redis

You will maintain APIs and improve platform reliability.
"""

AMBIGUOUS_LLM_JOB_JSON = """
{
  "title": "Software Engineer",
  "required_skills": ["Python", "FastAPI", "PostgreSQL", "Redis"],
  "preferred_skills": [],
  "responsibilities": ["Maintain APIs", "Improve platform reliability"],
  "experience_required_years": null,
  "education_requirements": [],
  "keywords": []
}
"""

MINIMAL_JD_TEXT = """Open Role

Join our team. Responsibilities will be discussed during interviews.
"""

MINIMAL_LLM_JOB_JSON = """
{
  "title": "Open Role",
  "required_skills": [],
  "preferred_skills": [],
  "responsibilities": [],
  "experience_required_years": null,
  "education_requirements": [],
  "keywords": []
}
"""

OVERLAPPING_LLM_JOB_JSON = """
{
  "title": "Backend Engineer",
  "required_skills": ["Java", "Kafka"],
  "preferred_skills": ["Java", "Docker"],
  "responsibilities": [],
  "experience_required_years": null,
  "education_requirements": [],
  "keywords": []
}
"""

MALFORMED_LLM_JOB_RESPONSE = "Here is the parsed job: { incomplete"
