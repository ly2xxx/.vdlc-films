"""Ollama Cloud chat client. Tests inject post_json; nothing here runs on import."""

import json
import urllib.request
from typing import Any, Callable, Iterable

from vdlc.config import load_config


def post_json(url: str, headers: dict[str, str], body: dict) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def chat(
    prompt: str,
    model: str,
    images: Iterable[str] = (),
    as_json: bool = True,
    post_json: Callable[[str, dict[str, str], dict], dict] = post_json,
) -> Any:
    cfg = load_config()
    url = f"{cfg.ollama_host.rstrip('/')}/api/chat"
    headers = {"Authorization": f"Bearer {cfg.ollama_api_key or ''}"}
    body: dict = {
        "model": model,
        "messages": [{"role": "user", "content": prompt, "images": list(images)}],
        "stream": False,
    }
    if as_json:
        body["format"] = "json"
    response = post_json(url, headers, body)
    if not as_json:
        return response["message"]["content"]
    try:
        return json.loads(response["message"]["content"])
    except json.JSONDecodeError:
        second = post_json(url, headers, body)
        return json.loads(second["message"]["content"])
