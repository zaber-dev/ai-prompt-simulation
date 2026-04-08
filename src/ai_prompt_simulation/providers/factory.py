"""Provider factory for selecting built-in LLM backends by name."""

from __future__ import annotations

from ai_prompt_simulation.providers.base import (
    GeminiProvider,
    LLMProvider,
    MockProvider,
    OpenAIProvider,
)


def create_provider(
    provider_name: str = "mock",
    *,
    model: str | None = None,
    api_key: str | None = None,
) -> LLMProvider:
    """Create a provider instance from a short provider identifier."""
    normalized = provider_name.strip().lower()

    if normalized == "mock":
        return MockProvider()
    if normalized == "openai":
        return OpenAIProvider(model=model or "gpt-4o-mini", api_key=api_key)
    if normalized == "gemini":
        return GeminiProvider(model=model or "gemini-2.0-flash", api_key=api_key)

    raise ValueError(
        f"unsupported provider '{provider_name}'. Supported providers: mock, openai, gemini"
    )
