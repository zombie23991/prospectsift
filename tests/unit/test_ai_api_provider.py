import pytest

from prospectsift.providers.llm.ai_api import AIAPIProvider


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


@pytest.mark.parametrize(
    ("vendor", "payload", "expected_path", "expected_text"),
    [
        ("openai", {"choices": [{"message": {"content": "openai answer"}}]}, "/chat/completions", "openai answer"),
        ("anthropic", {"content": [{"text": "claude answer"}]}, "/v1/messages", "claude answer"),
        ("gemini", {"candidates": [{"content": {"parts": [{"text": "gemini answer"}]}}]}, ":generateContent", "gemini answer"),
    ],
)
def test_complete_text_uses_vendor_request_shape(monkeypatch, vendor, payload, expected_path, expected_text):
    sent = {}

    def fake_post(url, **kwargs):
        sent.update(url=url, **kwargs)
        return FakeResponse(payload)

    monkeypatch.setattr("prospectsift.providers.llm.ai_api.requests.post", fake_post)
    provider = AIAPIProvider(vendor, "", "synthetic-key", "synthetic-model")

    assert provider.complete_text("Hello") == expected_text
    assert expected_path in sent["url"]
    if vendor != "gemini":
        assert sent["json"]["model"] == "synthetic-model"


def test_hosted_ai_api_requires_api_key():
    provider = AIAPIProvider("openai", "", None, "synthetic-model")

    with pytest.raises(ValueError, match="API key"):
        provider.complete_text("Hello")
