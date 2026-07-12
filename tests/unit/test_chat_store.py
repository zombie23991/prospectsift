import pytest

from prospectsift.web.state import ChatStore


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
