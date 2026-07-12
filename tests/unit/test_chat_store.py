import pytest

from prospectsift.web.state import ChatStore, RunStore


def test_chat_store_separates_domains_and_returns_a_copy():
    store = ChatStore()
    store.append("first.example", "user", "Question")
    store.append("second.example", "assistant", "Answer")

    first = store.list("first.example")
    first.clear()

    assert [item.content for item in store.list("first.example")] == ["Question"]
    assert [item.content for item in store.list("second.example")] == ["Answer"]


def test_chat_store_clears_one_or_all_threads():
    store = ChatStore()
    store.append("first.example", "user", "First")
    store.append("second.example", "user", "Second")

    store.clear("first.example")
    assert store.list("first.example") == []
    assert len(store.list("second.example")) == 1

    store.clear_all()
    assert store.list("second.example") == []


@pytest.mark.parametrize(("role", "content"), [("system", "Text"), ("user", "  ")])
def test_chat_store_rejects_invalid_messages(role, content):
    store = ChatStore()

    with pytest.raises(ValueError):
        store.append("example.com", role, content)


def test_chat_store_summarizes_threads_by_recent_activity():
    store = ChatStore()
    store.append("first.example", "user", "First question")
    store.append("second.example", "assistant", "Latest answer")

    threads = store.threads()

    assert [item.domain for item in threads] == ["second.example", "first.example"]
    assert threads[0].last_message == "Latest answer"


def test_run_store_tracks_discovery_and_exposes_safe_payload():
    store = RunStore()
    run = store.begin([], ("serpapi", "requests"), source="discovery", query="B2B", status="Discovering")

    store.set_domains(run, ["first.example", "second.example"])
    store.record_error(run, "second.example", "Unavailable")
    store.finish(run)
    payload = store.payload(run.id)

    assert payload is not None
    assert payload["source"] == "discovery"
    assert payload["domains"] == ["first.example", "second.example"]
    assert payload["status"] == "Failed"
    assert payload["progress"] == 50
