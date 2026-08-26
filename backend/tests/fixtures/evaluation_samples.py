from app.domain.job import JobDescription
from app.domain.resume import Experience, Project, Resume

BACKEND_JOB = JobDescription(
    job_id="JOB001",
    title="Backend Engineer",
    required_skills=["Java", "Spring Boot", "Kafka"],
    preferred_skills=["Docker"],
    responsibilities=["Build REST APIs"],
    experience_required_years=3,
    education_requirements=["Computer Science"],
)

BACKEND_RESUME = Resume(
    candidate_id="C001",
    name="Jane Doe",
    skills=["Java", "Spring Boot", "Kafka"],
    experience=[
        Experience(
            company="Acme Corp",
            role="Senior Backend Engineer",
            years=4,
            skills=["Java", "Kafka"],
            responsibilities=["Built REST APIs using Spring Boot"],
        )
    ],
    projects=[
        Project(
            name="Order Processing System",
            description="Event-driven pipeline",
            technologies=["Java", "Kafka"],
        )
    ],
    education=[],
    certifications=[],
)

VALID_LLM_EVALUATION_JSON = """
{
  "requirement_scores": [
    {
      "requirement": "Java",
      "score": 95,
      "evidence": "4 years Java experience at Acme Corp",
      "missing_data": false,
      "missing_reason": null
    },
    {
      "requirement": "Spring Boot",
      "score": 90,
      "evidence": "Built REST APIs using Spring Boot at Acme Corp",
      "missing_data": false,
      "missing_reason": null
    },
    {
      "requirement": "Kafka",
      "score": 88,
      "evidence": "Used Kafka in Order Processing System project",
      "missing_data": false,
      "missing_reason": null
    },
    {
      "requirement": "Docker",
      "score": null,
      "evidence": null,
      "missing_data": true,
      "missing_reason": "No Docker experience listed in candidate data"
    }
  ],
  "strengths": ["Strong Java backend experience", "Kafka project experience"],
  "gaps": ["No Docker experience listed"],
  "recommendation": "Strong Match"
}
"""

FABRICATED_EVIDENCE_JSON = """
{
  "requirement_scores": [
    {
      "requirement": "Java",
      "score": 95,
      "evidence": "10 years Java at MegaCorp International",
      "missing_data": false,
      "missing_reason": null
    }
  ],
  "strengths": [],
  "gaps": [],
  "recommendation": "Strong Match"
}
"""

MALFORMED_LLM_EVALUATION = "Here is the evaluation: { not valid json"
