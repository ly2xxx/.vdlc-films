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

## Phase 3: Sketch pictures and gemini backend marker

Status: passed. Files: `vdlc/pictures.py`, `tests/test_pictures.py`.

In sketch mode `pictures_film` hands off to `_pictures_sketch`, which copies each panel's scene sketch crop to `book/pictures/<panel-id>.jpg` (RGB, JPEG q85, longer side at most 1536 px, never upscaled) with no model call, keeps existing pictures and their previous check, and fails a panel whose scene has no sketch. Gemini-mode entries now carry `"backend": "gemini"`.

Commands: `python -m pytest tests/test_pictures.py -v` → 34 passed (phase check exit 0).

Deviations:
- The crop path in the report row is relative to `film.root` after `resolve()` (`films/001-walter-dad/sketches/s2a-commute.jpg`); relative to the cwd without resolving it kept the `scenes/../` segment, which is not the repo-relative path the spec asks for.
- The two Gemini-mode blocked-term entries built in `pictures_film` also get `"backend": "gemini"` (spec behaviour 27: every Gemini entry).
- `_save_sketch_jpeg` converts inside the `with` block and saves after it; same result as the plan's code.
- Added `test_pictures_sketch_scales_down_large_crop` (3000x1000 → 1536x512) and updated the exact Gemini entry in `test_vision_pass_first_time_writes_checks_and_exit_0` to include the backend, as the plan asks.

## Phase 4: Book backend metadata and sketch-draft title page

Status: passed. Files: `vdlc/book.py`, `tests/test_book.py`.

`book_film` resolves the backend first (bad settings exit 2), records `book.json["backend"]` as `gemini`, `sketch` or `mixed` from the page checks (a missing backend counts as `gemini`), and when it isn't `gemini` draws "Sketch draft: pictures are the notebook sketches" on the title page at 11 pt, `height - 180`, through `_draw_text`, and adds a `warn` `backend` report row.

Commands: `python -m pytest tests/test_book.py -v` → 30 passed; `verify --full` → whole suite 230 passed, Verify blocks of phases 1–4 passed (exit 0).

Deviations: the draft line passes `max_width=text_width` to `_draw_text` so it wraps like the logline; the `book.json` key set in `test_manifest_shape_and_repo_relative_paths` now includes `backend`.

