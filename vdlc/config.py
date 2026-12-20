"""Model names, hosts and keys, read from the environment with defaults."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    text_model: str
    vision_model: str
    image_model: str
    ollama_host: str
    ollama_api_key: str | None
    gemini_api_key: str | None


def load_config() -> Config:
    return Config(
        text_model=os.environ.get("VDLC_TEXT_MODEL", "deepseek-v4.1-flash:cloud"),
        vision_model=os.environ.get("VDLC_VISION_MODEL", "qwen3-vl:235b-cloud"),
        image_model=os.environ.get("VDLC_IMAGE_MODEL", "gemini-nano-banana-2.1"),
        ollama_host=os.environ.get("OLLAMA_HOST", "https://ollama.com"),
        ollama_api_key=os.environ.get("OLLAMA_API_KEY"),
        gemini_api_key=os.environ.get("GEMINI_API_KEY"),
    )
