## Phase 1: Config backend resolution and main error path

Status: passed. Files: `vdlc/config.py`, `vdlc/__main__.py`, `tests/test_config.py`, `tests/test_main.py`.

Added `ConfigError`, `Config.image_backend` (from `VDLC_IMAGE_BACKEND`, stripped and lower-cased, default `auto`) and `resolve_backend(cfg)`. `main` turns `ConfigError` into the one-row fail `input` report and exit 2.

Commands: `python -m pytest tests/test_config.py tests/test_main.py -v` → 24 passed (phase check exit 0).

Deviations: none.

