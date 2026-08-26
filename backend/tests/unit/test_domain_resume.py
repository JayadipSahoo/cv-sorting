from app.domain.resume import Certification, Contact, Education, Experience, Project, Resume


def test_resume_model_accepts_valid_payload():
    resume = Resume(
        candidate_id="C001",
        name="Jane Doe",
        contact=Contact(email="jane.doe@example.com", phone="+1-555-0100"),
        skills=["Java", "Spring Boot"],
        experience=[
            Experience(
                company="Acme Corp",
                role="Senior Backend Engineer",
                years=4,
                skills=["Java"],
                responsibilities=["Built services"],
            )
        ],
        education=[
            Education(degree="B.Tech", field="Computer Science", institution="State University")
        ],
        projects=[
            Project(
                name="Order Processing System",
                description="Kafka pipeline",
                technologies=["Kafka"],
            )
        ],
        certifications=[
            Certification(name="OCP Java SE", issuer="Oracle", year=2022)
        ],
    )

    assert resume.name == "Jane Doe"
    assert resume.contact.email == "jane.doe@example.com"
    assert resume.experience[0].years == 4.0


def test_resume_missing_optional_fields_are_null_or_empty():
    resume = Resume(candidate_id="C002", name="Unknown Candidate")
    assert resume.contact.email is None
    assert resume.contact.phone is None
    assert resume.skills == []
    assert resume.experience == []
    assert resume.education == []
    assert resume.projects == []
    assert resume.certifications == []


def test_experience_years_null_means_unknown():
    exp = Experience(company="Acme", role="Engineer", years=None)
    assert exp.years is None


def test_resume_rejects_empty_name():
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        Resume(candidate_id="C003", name="   ")
