import os
from typing import Any

import requests

from prospectsift.messaging.parsers import parse_llm_json
from prospectsift.models import MessagingResult


class OllamaProvider:
    name = "ollama"

    def generate(self, prompt: str) -> MessagingResult:
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
        model = os.getenv("OLLAMA_MODEL", "llama3.1:8b")
        timeout = int(os.getenv("OLLAMA_TIMEOUT_SECONDS", "300") or "300")
        try:
            response = requests.post(
                f"{base_url}/api/generate",
                json={
                    "model": model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.3, "num_predict": 700},
                },
                timeout=timeout,
            )
            response.raise_for_status()
            data: dict[str, Any] = response.json()
        except Exception as exc:
            return MessagingResult(provider=self.name, status="error", notes=str(exc)[:220])
        raw = data.get("response")
        if not isinstance(raw, str) or not raw.strip():
            return MessagingResult(provider=self.name, status="error", notes="Empty Ollama response")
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
        )
