# Build log: 002-vdlc-book-piece-2-canvas-from

## Phase 1: Fix piece-1 gaps and test isolation

Status: passed. Files: vdlc/vault.py, vdlc/__main__.py, tests/conftest.py, tests/test_vault.py, tests/test_main.py.

`load_film` now raises `FileNotFoundError` for a missing film folder or `scenes/`, and `check` turns that into exit 2 with a failure row. `Card.negative_terms` also reads the first `> ` quote under `## Negative terms`. An autouse fixture clears `GITHUB_STEP_SUMMARY` for every test.

- `sdlc_stage.py verify --feature 002-vdlc-book-piece-2-canvas-from --phase 1` → passed (`python -m pytest tests/test_vault.py tests/test_main.py -v`: 22 passed).

Deviations: the plan wrote `Report("VDLC").add(...).emit()` as one chain, but `Report.add` returns `None` (piece 1), so the report is built in three statements with the same effect. The `real_summary` session fixture restores the previous `GITHUB_STEP_SUMMARY` value on teardown.

## Phase 2: Vision, scene files and sketch crops

Status: passed. Files: requirements.txt, vdlc/canvas.py, tests/test_canvas.py.

Added `vdlc/canvas.py` with `SceneSpec`, the vision prompt and `request_page`, `parse_reply`, bbox clamping with the 5 % area rule, JPEG quality-85 crops, and `write_scene`, which writes Facts-format scene files with `[guess: …]` lines. Pillow was added to `requirements.txt`.

- `sdlc_stage.py verify --feature 002-vdlc-book-piece-2-canvas-from --phase 2` → passed (`python -m pytest tests/test_canvas.py -v`: 4 passed).

Deviations: `write_scene` also writes a `## Transcribed from the notebook` quote block when the vision reply has a transcription. The plan's required headings and keys are unchanged, and this matches the hand-written scene cards.

## Phase 3: Cards and canvas layout

Status: passed. Files: vdlc/canvas.py, tests/test_canvas.py.

Added `SceneRecord`, `ensure_cards`, which lints and creates missing character and prop cards and never touches existing ones, and `build_canvas`, which lays out scene groups, scene and sketch nodes, card nodes and edges with the Facts ids and positions.

- `sdlc_stage.py verify --feature 002-vdlc-book-piece-2-canvas-from --phase 3` → passed (`python -m pytest tests/test_canvas.py -v`: 8 passed).

Deviations: none.
