import json

import pytest

from vdlc.ollama import chat


def _fake(replies, calls):
    def fake(url, headers, body):
        calls.append((url, headers, body))
        return {"message": {"content": replies[min(len(calls), len(replies)) - 1]}}

    return fake


def test_chat_parses_json_and_sends_expected_request(monkeypatch):
    monkeypatch.setenv("OLLAMA_HOST", "https://example.test")
    monkeypatch.setenv("OLLAMA_API_KEY", "secret")
    calls = []
    result = chat("hello", model="m1", images=("aW1n",), as_json=True, post_json=_fake(['{"ok": true}'], calls))
    assert result == {"ok": True}
    assert len(calls) == 1
    url, headers, body = calls[0]
    assert url == "https://example.test/api/chat"
    assert headers["Authorization"] == "Bearer secret"
    assert body["model"] == "m1"
    assert body["messages"][0]["content"] == "hello"
    assert body["messages"][0]["images"] == ["aW1n"]
    assert body["stream"] is False
    assert body["format"] == "json"


def test_chat_retries_once_on_invalid_json(monkeypatch):
    monkeypatch.setenv("OLLAMA_API_KEY", "secret")
    calls = []
    result = chat("hello", model="m1", post_json=_fake(["not json", '{"ok": 2}'], calls))
    assert result == {"ok": 2}
    assert len(calls) == 2
    assert calls[0] == calls[1]


def test_chat_raises_after_two_invalid_json_replies(monkeypatch):
    monkeypatch.setenv("OLLAMA_API_KEY", "secret")
    calls = []
    with pytest.raises(json.JSONDecodeError):
        chat("hello", model="m1", post_json=_fake(["not json"], calls))
    assert len(calls) == 2
