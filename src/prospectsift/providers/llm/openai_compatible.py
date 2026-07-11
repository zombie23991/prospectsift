from __future__ import annotations

from typing import Any

import requests

from prospectsift.messaging.parsers import parse_llm_json, parse_research_fields
from prospectsift.models import MessagingResult
from prospectsift.secrets import redact


class OpenAICompatibleProvider:
    name = "openai_compatible"

    def __init__(self, base_url: str, api_key: str | None, model: str, timeout: int = 60) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def generate(self, prompt: str) -> MessagingResult:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json={
                    "model": self.model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.3,
                },
                timeout=self.timeout,
            )
            response.raise_for_status()
            data: dict[str, Any] = response.json()
            raw = data["choices"][0]["message"]["content"]
        except Exception as exc:
            return MessagingResult(
                provider=self.name,
                status="error",
                notes=redact(str(exc), [self.api_key]),
            )
        parsed, error = parse_llm_json(str(raw))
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
