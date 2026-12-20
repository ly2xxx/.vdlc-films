## Phase 1: Config backend resolution and main error path

Status: passed. Files: `vdlc/config.py`, `vdlc/__main__.py`, `tests/test_config.py`, `tests/test_main.py`.

Added `ConfigError`, `Config.image_backend` (from `VDLC_IMAGE_BACKEND`, stripped and lower-cased, default `auto`) and `resolve_backend(cfg)`. `main` turns `ConfigError` into the one-row fail `input` report and exit 2.

Commands: `python -m pytest tests/test_config.py tests/test_main.py -v` → 24 passed (phase check exit 0).

Deviations: none.

## Phase 2: Sketch mode for refs

Status: passed. Files: `vdlc/refs.py`, `tests/conftest.py`, `tests/test_refs.py`.

`refs_film` resolves the backend right after loading the film; in sketch mode it reads the script, adds the `backend` warn row and one `ok` "sketch draft: no sheet" row per selected character and prop id, and returns with no model call. An autouse fixture sets `GEMINI_API_KEY=test-key` so existing tests stay on the Gemini path.

Commands: `python -m pytest tests/test_refs.py -v` → 25 passed (phase check exit 0).

Deviations: `selected_ids` returns `(character_ids, prop_ids)`, so the sketch rows list characters then props, item = the card id.

