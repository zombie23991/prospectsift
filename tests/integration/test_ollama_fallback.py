from prospectsift.providers.llm.ollama import OllamaProvider


def test_ollama_provider_returns_error_on_connection_failure(monkeypatch):
    def fail(*args, **kwargs):
        raise RuntimeError("offline")

    monkeypatch.setattr("requests.post", fail)
    result = OllamaProvider().generate("prompt")
    assert result.status == "error"
