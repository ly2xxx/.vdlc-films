import base64

import pytest

from vdlc.gemini import GEMINI_URL, generate


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def test_generate_posts_to_gemini_and_returns_last_image_bytes(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "g-key")
    calls = []

    def fake(url, headers, body):
        calls.append((url, headers, body))
        return {"steps": [{"content": [
            {"type": "text", "text": "x"},
            {"type": "image", "data": _b64(b"one")},
            {"type": "image", "data": _b64(b"two")},
        ]}]}

    result = generate("prompt text", [], "3:2", "1K", post_json=fake)
    url, headers, body = calls[0]
    assert url == GEMINI_URL
    assert headers["x-goog-api-key"] == "g-key"
    assert body["response_format"] == {"type": "image", "aspect_ratio": "3:2", "image_size": "1K"}
    assert body["input"][0] == {"type": "text", "text": "prompt text"}
    assert result == b"two"


def test_generate_includes_reference_image_blocks(tmp_path):
    ref = tmp_path / "ref.jpg"
    ref.write_bytes(b"ref-bytes")
    calls = []

    def fake(url, headers, body):
        calls.append(body)
        return {"steps": [{"content": [{"type": "image", "data": _b64(b"img")}]}]}

    generate("p", [(ref, "character")], "9:16", "1K", post_json=fake)
    assert {"type": "image", "mime_type": "image/jpeg", "data": _b64(b"ref-bytes")} in calls[0]["input"]


def test_generate_raises_value_error_without_image_block():
    def fake(url, headers, body):
        return {"steps": [{"content": [{"type": "text", "text": "no"}]}]}

    with pytest.raises(ValueError, match="no image"):
        generate("p", [], "3:2", "1K", post_json=fake)
