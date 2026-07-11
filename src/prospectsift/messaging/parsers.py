import json
from typing import Any


def parse_llm_json(raw_response: str) -> tuple[dict[str, Any] | None, str | None]:
    try:
        parsed = json.loads(raw_response)
    except json.JSONDecodeError:
        block = extract_json_object(raw_response)
        if block is None:
            return None, "No JSON object found"
        try:
            parsed = json.loads(block)
        except json.JSONDecodeError as exc:
            return None, str(exc)
    if not isinstance(parsed, dict):
        return None, "JSON root is not an object"
    return parsed, None


def extract_json_object(raw_response: str) -> str | None:
    start = raw_response.find("{")
    end = raw_response.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    return raw_response[start : end + 1]


def parse_research_fields(parsed: dict[str, Any]) -> dict[str, str]:
    value = parsed.get("research_fields")
    if not isinstance(value, dict):
        return {}
    return {
        str(key): str(item).strip()
        for key, item in value.items()
        if isinstance(key, str) and isinstance(item, (str, int, float, bool)) and str(item).strip()
    }
