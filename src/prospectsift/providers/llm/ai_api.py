from __future__ import annotations

from typing import Any
from urllib.parse import quote

import requests

from prospectsift.messaging.parsers import parse_llm_json, parse_research_fields
from prospectsift.models import MessagingResult
from prospectsift.secrets import redact

DEFAULT_BASE_URLS = {
    "openai": "https://api.openai.com/v1",
    "anthropic": "https://api.anthropic.com",
    "gemini": "https://generativelanguage.googleapis.com/v1beta",
}


class AIAPIProvider:
    """Text generation through OpenAI, Anthropic, Gemini, or a compatible endpoint."""

    name = "ai_api"

    def __init__(
        self,
        vendor: str,
        base_url: str,
        api_key: str | None,
        model: str,
        timeout: int = 60,
    ) -> None:
        self.vendor = vendor
        self.base_url = (base_url or DEFAULT_BASE_URLS.get(vendor, "")).rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def complete_text(self, prompt: str) -> str:
        if not self.base_url or not self.model:
            raise ValueError("AI API requires a model and base URL.")
        if not self.api_key and self.vendor != "custom":
            raise ValueError("AI API requires an API key.")
        if self.vendor == "anthropic":
            return self._anthropic(prompt)
        if self.vendor == "gemini":
            return self._gemini(prompt)
        return self._openai_compatible(prompt)

    def generate(self, prompt: str) -> MessagingResult:
        try:
            raw = self.complete_text(prompt)
        except Exception as exc:
            return MessagingResult(
                provider=self.name,
                status="error",
                notes=redact(str(exc), [self.api_key]),
            )
        parsed, error = parse_llm_json(raw)
        if error or parsed is None:
            return MessagingResult(provider=self.name, status="error", notes=error or "Invalid JSON")
        return MessagingResult(
            provider=self.name,
            status="done",
            pain_hypothesis=str(parsed.get("pain_hypothesis", "")),
            why_this_prospect=str(parsed.get("why_this_prospect", "")),
            suggested_persona=str(parsed.get("suggested_persona", "")),
            first_message=str(parsed.get("first_message", "")),
            follow_up_1=str(parsed.get("follow_up_1", "")),
            follow_up_2=str(parsed.get("follow_up_2", "")),
            notes=str(parsed.get("notes", "")),
            research_fields=parse_research_fields(parsed),
        )

    def _openai_compatible(self, prompt: str) -> str:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        response = requests.post(
            f"{self.base_url}/chat/completions",
            headers=headers,
            json={"model": self.model, "messages": [{"role": "user", "content": prompt}]},
            timeout=self.timeout,
        )
        response.raise_for_status()
        data: dict[str, Any] = response.json()
        return str(data["choices"][0]["message"]["content"])

    def _anthropic(self, prompt: str) -> str:
        response = requests.post(
            f"{self.base_url}/v1/messages",
            headers={
                "Content-Type": "application/json",
                "x-api-key": self.api_key or "",
                "anthropic-version": "2023-06-01",
            },
            json={
                "model": self.model,
                "max_tokens": 1200,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=self.timeout,
        )
        response.raise_for_status()
        data: dict[str, Any] = response.json()
        return str(data["content"][0]["text"])

    def _gemini(self, prompt: str) -> str:
        response = requests.post(
            f"{self.base_url}/models/{quote(self.model, safe='')}:generateContent",
            headers={"Content-Type": "application/json", "x-goog-api-key": self.api_key or ""},
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=self.timeout,
        )
        response.raise_for_status()
        data: dict[str, Any] = response.json()
        return str(data["candidates"][0]["content"]["parts"][0]["text"])
