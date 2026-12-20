"""Gemini image generation (Nano Banana). The only module that calls the image model."""

import base64
from collections.abc import Callable
from pathlib import Path

from vdlc.config import load_config
from vdlc.ollama import post_json as default_post_json

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"


def generate(
    prompt: str,
    refs: list[tuple[Path, str]],
    aspect: str,
    size: str,
    post_json: Callable[[str, dict[str, str], dict], dict] | None = None,
) -> bytes:
    """Return the image bytes for an already-linted prompt and its reference images."""
    cfg = load_config()
    sender = post_json if post_json is not None else default_post_json
    input_blocks: list[dict] = [{"type": "text", "text": prompt}]
    for path, _kind in refs:
        data = base64.b64encode(Path(path).read_bytes()).decode("ascii")
        input_blocks.append({"type": "image", "mime_type": "image/jpeg", "data": data})
    body = {
        "model": cfg.image_model,
        "input": input_blocks,
        "response_format": {"type": "image", "aspect_ratio": aspect, "image_size": size},
    }
    response = sender(GEMINI_URL, {"x-goog-api-key": cfg.gemini_api_key or ""}, body)
    last_data = None
    for step in response.get("steps", []) if isinstance(response, dict) else []:
        for block in step.get("content", []) if isinstance(step, dict) else []:
            if isinstance(block, dict) and block.get("type") == "image" and "data" in block:
                last_data = block["data"]
    if last_data is None:
        raise ValueError("Gemini response has no image block")
    return base64.b64decode(last_data)
