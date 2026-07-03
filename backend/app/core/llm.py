# OpenAI/Anthropic/Gemini client wrapper
from abc import ABC, abstractmethod
from langchain_openai import ChatOpenAI
from langchain_core.language_models.chat_models import BaseChatModel

from app.config import get_settings


class LLMProvider(ABC):
    """Our own thin interface. Business/agent code depends on THIS,
    never directly on langchain_openai / langchain_google_genai / etc.
    That indirection is what makes the provider swappable without
    touching agent.py or any tool files."""

    @abstractmethod
    def get_client(self) -> BaseChatModel:
        ...


class OpenAIProvider(LLMProvider):
    def __init__(self, api_key: str, model: str):
        self._client = ChatOpenAI(
            api_key=api_key,
            model=model,
            temperature=0.3,   # low temp: this is extraction/scoring, not creative writing
        )

    def get_client(self) -> BaseChatModel:
        return self._client


# --- Placeholders, wired the same way when you add them later ---
#
# class GeminiProvider(LLMProvider):
#     def __init__(self, api_key: str, model: str):
#         from langchain_google_genai import ChatGoogleGenerativeAI
#         self._client = ChatGoogleGenerativeAI(api_key=api_key, model=model)
#     def get_client(self) -> BaseChatModel:
#         return self._client
#
# class AnthropicProvider(LLMProvider):
#     def __init__(self, api_key: str, model: str):
#         from langchain_anthropic import ChatAnthropic
#         self._client = ChatAnthropic(api_key=api_key, model=model)
#     def get_client(self) -> BaseChatModel:
#         return self._client


def get_llm_provider() -> LLMProvider:
    """Factory: reads LLM_PROVIDER from settings and returns the right
    concrete provider. This is the ONLY place that branches on provider name."""
    settings = get_settings()

    if settings.LLM_PROVIDER == "openai":
        return OpenAIProvider(api_key=settings.OPENAI_API_KEY, model=settings.LLM_MODEL)

    # elif settings.LLM_PROVIDER == "gemini":
    #     return GeminiProvider(api_key=settings.GEMINI_API_KEY, model=settings.LLM_MODEL)
    # elif settings.LLM_PROVIDER == "anthropic":
    #     return AnthropicProvider(api_key=settings.ANTHROPIC_API_KEY, model=settings.LLM_MODEL)

    raise ValueError(f"Unsupported LLM_PROVIDER: {settings.LLM_PROVIDER}")