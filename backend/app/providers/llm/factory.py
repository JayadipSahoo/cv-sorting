from app.config import Settings
from app.providers.llm.base import LLMProvider
from app.providers.llm.langchain_ollama import LangChainOllamaProvider


def create_llm_provider(settings: Settings) -> LLMProvider:
    """Return the LangChain→Ollama LLM provider (sole production LLM path)."""
    return LangChainOllamaProvider(settings)
