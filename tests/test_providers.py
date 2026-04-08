from __future__ import annotations

import pytest

from ai_prompt_simulation.providers.base import GeminiProvider, MockProvider, OpenAIProvider
from ai_prompt_simulation.providers.factory import create_provider


def test_create_provider_mock() -> None:
    provider = create_provider("mock")
    assert isinstance(provider, MockProvider)


def test_create_provider_openai_with_model() -> None:
    provider = create_provider("openai", model="gpt-4.1-mini")
    assert isinstance(provider, OpenAIProvider)
    assert provider.model == "gpt-4.1-mini"


def test_create_provider_gemini_with_model() -> None:
    provider = create_provider("gemini", model="gemini-2.5-flash")
    assert isinstance(provider, GeminiProvider)
    assert provider.model == "gemini-2.5-flash"


def test_create_provider_invalid_raises() -> None:
    with pytest.raises(ValueError):
        create_provider("not-real")
