import json

from prospectsift.models import MessagingResult, ResearchResult
from prospectsift.providers.base import BaseLLMProvider


def generate_messaging(result: ResearchResult, provider: BaseLLMProvider) -> MessagingResult:
    prompt = (
        "Create concise prospect research notes from this structured context. "
        "Use only the provided facts and return JSON with keys: pain_hypothesis, "
        "why_this_prospect, suggested_persona, first_message, follow_up_1, follow_up_2, notes.\n\n"
        f"{json.dumps(_compact_result(result), ensure_ascii=False)}"
    )
    return provider.generate(prompt)


def _compact_result(result: ResearchResult) -> dict[str, object]:
    return {
        "domain": result.domain,
        "company": result.company,
        "title": result.title,
        "description": result.description,
        "score": result.score.total,
        "category": result.category,
        "signals": [f"{signal.group}:{signal.name}" for signal in result.signals[:40]],
    }
