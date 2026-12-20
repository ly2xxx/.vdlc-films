"""Model names, hosts and keys, read from the environment with defaults."""

import os
from dataclasses import dataclass


class ConfigError(ValueError):
    pass


@dataclass(frozen=True)
class Config:
    text_model: str
    vision_model: str
    image_model: str
    ollama_host: str
    ollama_api_key: str | None
    gemini_api_key: str | None
    image_backend: str


def load_config() -> Config:
    return Config(
        text_model=os.environ.get("VDLC_TEXT_MODEL", "deepseek-v4.1-flash:cloud"),
        vision_model=os.environ.get("VDLC_VISION_MODEL", "qwen3-vl:235b-cloud"),
        image_model=os.environ.get("VDLC_IMAGE_MODEL", "gemini-nano-banana-2.1"),
        ollama_host=os.environ.get("OLLAMA_HOST", "https://ollama.com"),
        ollama_api_key=os.environ.get("OLLAMA_API_KEY"),
        gemini_api_key=os.environ.get("GEMINI_API_KEY"),
        image_backend=os.environ.get("VDLC_IMAGE_BACKEND", "auto").strip().lower(),
    )


def resolve_backend(cfg: Config) -> str:
    """Return "gemini" or "sketch" for the configured image backend."""
    if cfg.image_backend == "auto":
        return "gemini" if cfg.gemini_api_key else "sketch"
    if cfg.image_backend == "gemini":
        if not cfg.gemini_api_key:
            raise ConfigError("VDLC_IMAGE_BACKEND=gemini requires GEMINI_API_KEY")
        return "gemini"
    if cfg.image_backend == "sketch":
        return "sketch"
    raise ConfigError(
        f"invalid VDLC_IMAGE_BACKEND={cfg.image_backend!r}; expected auto, gemini or sketch"
    )
