import pytest

from vdlc.config import ConfigError, load_config, resolve_backend

VARS = ["VDLC_TEXT_MODEL", "VDLC_VISION_MODEL", "VDLC_IMAGE_MODEL", "OLLAMA_HOST", "OLLAMA_API_KEY", "GEMINI_API_KEY", "VDLC_IMAGE_BACKEND"]


def test_config_defaults(monkeypatch):
    for name in VARS:
        monkeypatch.delenv(name, raising=False)
    cfg = load_config()
    assert cfg.text_model == "deepseek-v4.1-flash:cloud"
    assert cfg.vision_model == "qwen3-vl:235b-cloud"
    assert cfg.image_model == "gemini-nano-banana-2.1"
    assert cfg.ollama_host == "https://ollama.com"
    assert cfg.ollama_api_key is None
    assert cfg.gemini_api_key is None
    assert cfg.image_backend == "auto"


def test_config_reads_environment(monkeypatch):
    values = {name: f"value-{i}" for i, name in enumerate(VARS)}
    for name, value in values.items():
        monkeypatch.setenv(name, value)
    cfg = load_config()
    assert cfg.text_model == values["VDLC_TEXT_MODEL"]
    assert cfg.vision_model == values["VDLC_VISION_MODEL"]
    assert cfg.image_model == values["VDLC_IMAGE_MODEL"]
    assert cfg.ollama_host == values["OLLAMA_HOST"]
    assert cfg.ollama_api_key == values["OLLAMA_API_KEY"]
    assert cfg.gemini_api_key == values["GEMINI_API_KEY"]


def test_image_backend_strips_and_lowercases(monkeypatch):
    monkeypatch.setenv("VDLC_IMAGE_BACKEND", "  SkEtCh  ")
    assert load_config().image_backend == "sketch"


def test_resolve_backend_auto_with_key(monkeypatch):
    monkeypatch.setenv("VDLC_IMAGE_BACKEND", "auto")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    assert resolve_backend(load_config()) == "gemini"


def test_resolve_backend_auto_without_key(monkeypatch):
    monkeypatch.delenv("VDLC_IMAGE_BACKEND", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert resolve_backend(load_config()) == "sketch"


def test_resolve_backend_auto_with_empty_key(monkeypatch):
    monkeypatch.delenv("VDLC_IMAGE_BACKEND", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "")
    assert resolve_backend(load_config()) == "sketch"


def test_resolve_backend_explicit_sketch(monkeypatch):
    monkeypatch.setenv("VDLC_IMAGE_BACKEND", "sketch")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    assert resolve_backend(load_config()) == "sketch"
    monkeypatch.delenv("GEMINI_API_KEY")
    assert resolve_backend(load_config()) == "sketch"


def test_resolve_backend_gemini_with_key(monkeypatch):
    monkeypatch.setenv("VDLC_IMAGE_BACKEND", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    assert resolve_backend(load_config()) == "gemini"


def test_resolve_backend_gemini_without_key_raises(monkeypatch):
    monkeypatch.setenv("VDLC_IMAGE_BACKEND", "gemini")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(ConfigError, match="GEMINI_API_KEY"):
        resolve_backend(load_config())


def test_resolve_backend_unknown_raises(monkeypatch):
    monkeypatch.setenv("VDLC_IMAGE_BACKEND", "wat")
    with pytest.raises(ConfigError, match="VDLC_IMAGE_BACKEND"):
        resolve_backend(load_config())


def test_resolve_backend_set_but_empty_raises(monkeypatch):
    monkeypatch.setenv("VDLC_IMAGE_BACKEND", "")
    with pytest.raises(ConfigError, match="VDLC_IMAGE_BACKEND"):
        resolve_backend(load_config())
