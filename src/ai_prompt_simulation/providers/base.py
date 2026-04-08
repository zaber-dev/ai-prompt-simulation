"""LLM provider abstraction and deterministic fallback provider."""

from __future__ import annotations

import json
import os
from abc import ABC, abstractmethod
from hashlib import sha256
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


class LLMProvider(ABC):
    """Abstract provider interface used by the simulator engine."""

    @abstractmethod
    def generate(self, prompt: str, seed: int) -> str:
        """Generate a model output for a prompt and deterministic seed."""


class MockProvider(LLMProvider):
    """Deterministic no-network provider for local tests and examples."""

    def generate(self, prompt: str, seed: int) -> str:
        digest = sha256(f"{seed}:{prompt}".encode()).hexdigest()[:12]
        return (
            "MockAgentResponse "
            f"seed={seed} token={digest} summary=The prompt appears processable by an autonomous agent."
        )


class OpenAIProvider(LLMProvider):
    """OpenAI chat-completions provider (optional network-backed provider)."""

    def __init__(
        self,
        model: str = "gpt-4o-mini",
        api_key: str | None = None,
        base_url: str = "https://api.openai.com/v1",
        timeout_seconds: float = 60.0,
    ) -> None:
        self.model = model
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def generate(self, prompt: str, seed: int) -> str:
        key = self.api_key or os.getenv("OPENAI_API_KEY")
        if not key:
            raise RuntimeError("OPENAI_API_KEY is required for provider=openai")

        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0,
            "user": f"prompt-sim-seed-{seed}",
        }

        data = _post_json(
            url=f"{self.base_url}/chat/completions",
            payload=payload,
            headers={"Authorization": f"Bearer {key}"},
            timeout_seconds=self.timeout_seconds,
            provider_name="openai",
        )

        choices = data.get("choices", [])
        if not choices:
            raise RuntimeError("openai response did not include choices")

        first_choice = choices[0]
        if not isinstance(first_choice, dict):
            raise RuntimeError("openai response choice format was invalid")

        message = first_choice.get("message", {})
        if not isinstance(message, dict):
            raise RuntimeError("openai response message format was invalid")

        content = message.get("content", "")
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("openai response content was empty")

        return content


class GeminiProvider(LLMProvider):
    """Google Gemini provider via Generative Language API."""

    def __init__(
        self,
        model: str = "gemini-2.0-flash",
        api_key: str | None = None,
        base_url: str = "https://generativelanguage.googleapis.com/v1beta",
        timeout_seconds: float = 60.0,
    ) -> None:
        self.model = model
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def generate(self, prompt: str, seed: int) -> str:
        key = self.api_key or os.getenv("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY is required for provider=gemini")

        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0,
                "candidateCount": 1,
                "responseMimeType": "text/plain",
            },
            "safetySettings": [],
            "cachedContent": None,
        }

        encoded_model = quote(self.model, safe="")
        data = _post_json(
            url=f"{self.base_url}/models/{encoded_model}:generateContent?key={key}",
            payload=payload,
            headers={},
            timeout_seconds=self.timeout_seconds,
            provider_name="gemini",
        )

        candidates = data.get("candidates", [])
        if not candidates:
            raise RuntimeError("gemini response did not include candidates")

        first_candidate = candidates[0]
        if not isinstance(first_candidate, dict):
            raise RuntimeError("gemini response candidate format was invalid")

        content_obj = first_candidate.get("content", {})
        if not isinstance(content_obj, dict):
            raise RuntimeError("gemini response content format was invalid")

        parts = content_obj.get("parts", [])
        if not isinstance(parts, list):
            raise RuntimeError("gemini response parts format was invalid")

        text_parts: list[str] = []
        for part in parts:
            if isinstance(part, dict):
                text = part.get("text")
                if isinstance(text, str):
                    text_parts.append(text)

        content = "\n".join(text_parts).strip()
        if not content:
            raise RuntimeError("gemini response content was empty")

        return content


def _post_json(
    url: str,
    payload: dict[str, Any],
    headers: dict[str, str],
    timeout_seconds: float,
    provider_name: str,
) -> dict[str, Any]:
    request_headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        **headers,
    }
    request = Request(
        url=url,
        data=json.dumps(payload).encode("utf-8"),
        headers=request_headers,
        method="POST",
    )

    try:
        with urlopen(request, timeout=timeout_seconds) as response:
            response_text = response.read().decode("utf-8")
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"{provider_name} API error {exc.code}: {body}") from exc
    except URLError as exc:
        raise RuntimeError(f"{provider_name} network error: {exc.reason}") from exc

    try:
        parsed = json.loads(response_text)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"{provider_name} returned invalid JSON") from exc

    if not isinstance(parsed, dict):
        raise RuntimeError(f"{provider_name} returned unexpected payload type")

    return parsed
