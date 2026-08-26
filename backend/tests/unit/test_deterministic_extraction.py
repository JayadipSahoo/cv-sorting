from app.services.extraction.deterministic import extract_deterministic_fields
from tests.fixtures.resume_samples import SAMPLE_RESUME_PLAINTEXT


def test_deterministic_extracts_email_phone_name():
    fields = extract_deterministic_fields(SAMPLE_RESUME_PLAINTEXT)
    assert fields.email == "jane.doe@example.com"
    assert fields.phone == "+1-555-0100"
    assert fields.name == "Jane Doe"


def test_deterministic_missing_contact_is_none():
    fields = extract_deterministic_fields("Skills\nPython\n")
    assert fields.email is None
    assert fields.phone is None
