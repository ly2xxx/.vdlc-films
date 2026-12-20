from vdlc.config import load_config

VARS = ["VDLC_TEXT_MODEL", "VDLC_VISION_MODEL", "VDLC_IMAGE_MODEL", "OLLAMA_HOST", "OLLAMA_API_KEY", "GEMINI_API_KEY"]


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
