from pathlib import Path

from app.domain.job import JobDescription
from app.domain.resume import Experience, Project, Resume
from app.domain.skill import CanonicalSkill
from app.services.normalization.alias_map import AliasMapSkillNormalizer
from app.services.normalization.identity import IdentitySkillNormalizer
from app.services.normalization.service import (
    apply_to_job,
    apply_to_resume,
    create_skill_normalizer,
)

ALIASES_PATH = Path(__file__).resolve().parents[2] / "app" / "data" / "skill_aliases.json"


def test_js_and_javascript_normalize_to_javascript():
    normalizer = AliasMapSkillNormalizer.from_json_file(ALIASES_PATH)
    assert normalizer.normalize("JS") == "JavaScript"
    assert normalizer.normalize("Javascript") == "JavaScript"
    assert normalizer.normalize("javascript") == "JavaScript"
    assert normalizer.normalize("JavaScript") == "JavaScript"


def test_postgres_normalizes_to_postgresql():
    normalizer = AliasMapSkillNormalizer.from_json_file(ALIASES_PATH)
    assert normalizer.normalize("Postgres") == "PostgreSQL"
    assert normalizer.normalize("postgresql") == "PostgreSQL"


def test_unknown_skill_is_left_unchanged():
    normalizer = AliasMapSkillNormalizer.from_json_file(ALIASES_PATH)
    assert normalizer.normalize("GraphQL") == "GraphQL"
    assert normalizer.normalize("  Custom Framework  ") == "Custom Framework"


def test_normalize_many_dedupes_aliases():
    normalizer = AliasMapSkillNormalizer.from_json_file(ALIASES_PATH)
    assert normalizer.normalize_many(["JS", "Javascript", "JavaScript", "Postgres"]) == [
        "JavaScript",
        "PostgreSQL",
    ]


def test_false_equivalence_react_is_not_react_native():
    normalizer = AliasMapSkillNormalizer.from_json_file(ALIASES_PATH)
    assert normalizer.normalize("React") == "React"
    assert normalizer.normalize("React Native") == "React Native"
    assert normalizer.normalize("React") != normalizer.normalize("React Native")


def test_false_equivalence_java_is_not_javascript():
    normalizer = AliasMapSkillNormalizer.from_json_file(ALIASES_PATH)
    assert normalizer.normalize("Java") == "Java"
    assert normalizer.normalize("JS") == "JavaScript"
    assert normalizer.normalize("Java") != normalizer.normalize("JavaScript")
    assert normalizer.normalize("Java") != normalizer.normalize("JS")


def test_false_equivalence_c_family_languages_stay_distinct():
    normalizer = AliasMapSkillNormalizer.from_json_file(ALIASES_PATH)
    assert normalizer.normalize("C") == "C"
    assert normalizer.normalize("C++") == "C++"
    assert normalizer.normalize("cpp") == "C++"
    assert normalizer.normalize("C#") == "C#"
    assert normalizer.normalize("csharp") == "C#"
    names = {
        normalizer.normalize("C"),
        normalizer.normalize("C++"),
        normalizer.normalize("C#"),
    }
    assert names == {"C", "C++", "C#"}


def test_false_equivalence_node_is_not_nextjs():
    normalizer = AliasMapSkillNormalizer.from_json_file(ALIASES_PATH)
    assert normalizer.normalize("Node.js") == "Node.js"
    assert normalizer.normalize("Next.js") == "Next.js"
    assert normalizer.normalize("nodejs") != normalizer.normalize("Next.js")


def test_false_equivalence_python_is_not_pytorch():
    normalizer = AliasMapSkillNormalizer.from_json_file(ALIASES_PATH)
    assert normalizer.normalize("py") == "Python"
    assert normalizer.normalize("PyTorch") == "PyTorch"
    assert normalizer.normalize("Python") != normalizer.normalize("PyTorch")


def test_false_equivalence_aws_is_not_gcp():
    normalizer = AliasMapSkillNormalizer.from_json_file(ALIASES_PATH)
    assert normalizer.normalize("AWS") == "Amazon Web Services"
    assert normalizer.normalize("GCP") == "Google Cloud Platform"
    assert normalizer.normalize("AWS") != normalizer.normalize("GCP")


def test_identity_normalizer_is_replaceable_no_op():
    identity = IdentitySkillNormalizer()
    assert identity.normalize("JS") == "JS"
    assert identity.normalize("Postgres") == "Postgres"


def test_create_skill_normalizer_loads_alias_map(test_settings):
    normalizer = create_skill_normalizer(test_settings)
    assert isinstance(normalizer, AliasMapSkillNormalizer)
    assert normalizer.normalize("JS") == "JavaScript"


def test_canonical_skill_model():
    skill = CanonicalSkill(name="  JavaScript  ")
    assert skill.name == "JavaScript"


def test_apply_to_resume_normalizes_nested_skills():
    normalizer = AliasMapSkillNormalizer.from_json_file(ALIASES_PATH)
    resume = Resume(
        candidate_id="C001",
        name="Jane Doe",
        skills=["JS", "React Native"],
        experience=[
            Experience(company="Acme", role="Engineer", skills=["Javascript", "Java"])
        ],
        projects=[
            Project(name="App", technologies=["postgres", "React Native"])
        ],
    )
    normalized = apply_to_resume(resume, normalizer)
    assert normalized.skills == ["JavaScript", "React Native"]
    assert normalized.experience[0].skills == ["JavaScript", "Java"]
    assert normalized.projects[0].technologies == ["PostgreSQL", "React Native"]


def test_apply_to_job_keeps_required_and_preferred_separate():
    normalizer = AliasMapSkillNormalizer.from_json_file(ALIASES_PATH)
    job = JobDescription(
        job_id="JOB001",
        title="Engineer",
        required_skills=["JS", "Java"],
        preferred_skills=["Javascript", "Docker"],
    )
    normalized = apply_to_job(job, normalizer)
    assert normalized.required_skills == ["JavaScript", "Java"]
    assert normalized.preferred_skills == ["Docker"]
