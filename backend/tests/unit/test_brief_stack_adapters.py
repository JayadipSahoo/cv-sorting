from app.providers.llm.base import LLMMessage, LLMResponse
from app.providers.llm.exceptions import LLMUnavailableError
from app.providers.llm.factory import create_llm_provider
from app.providers.llm.langchain_ollama import LangChainOllamaProvider
from app.services.extraction.pyresparser_compat import extract_pyresparser_fields
from app.services.parsing.open_resume import OpenResumeParser


def test_create_llm_provider_is_langchain_only(test_settings):
    provider = create_llm_provider(test_settings)
    assert isinstance(provider, LangChainOllamaProvider)


def test_langchain_provider_uses_injected_chat_model(test_settings):
    class FakeChat:
        def invoke(self, messages):
            return type("R", (), {"content": '{"ok": true}'})()

        def bind(self, **kwargs):
            return self

    provider = LangChainOllamaProvider(test_settings, chat_model=FakeChat())
    response = provider.generate(
        [LLMMessage(role="user", content="hi")],
        format_json=True,
    )
    assert isinstance(response, LLMResponse)
    assert "ok" in response.content


def test_langchain_provider_reports_missing_extra(test_settings):
    provider = LangChainOllamaProvider(test_settings, chat_model=None)
    try:
        provider.generate([LLMMessage(role="user", content="x")])
        assert False, "expected unavailable"
    except LLMUnavailableError as exc:
        assert "langchain" in str(exc).lower() or "capstone" in str(exc).lower()


def test_pyresparser_compat_extracts_contact_and_skills():
    text = """
Jane Doe
Email: jane@example.com
Phone: +1-555-0100

Skills:
Java, Spring Boot, Kafka

Experience:
Backend Engineer at Acme
""".strip()
    result = extract_pyresparser_fields(text)
    assert result.name == "Jane Doe"
    assert result.email == "jane@example.com"
    assert "Java" in result.skills
    assert any("Acme" in line for line in result.experience)


def test_open_resume_parser_fields_from_text():
    parser = OpenResumeParser()
    fields = parser.extract_fields_from_text(
        "Priya Sharma\nSkills:\nJava, Kafka\nExperience:\nEngineer at Acme"
    )
    assert fields.name == "Priya Sharma"
    assert "Java" in fields.skills
