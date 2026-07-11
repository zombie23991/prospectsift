from prospectsift.models import MessagingResult


class NoopLLMProvider:
    name = "noop"

    def generate(self, prompt: str) -> MessagingResult:
        return MessagingResult(provider=self.name, status="skipped", notes="LLM disabled")
