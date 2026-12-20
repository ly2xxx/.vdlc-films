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

## Phase 4: Canvas command, skip/force and check integration

Status: passed. Files: vdlc/canvas.py, vdlc/__main__.py, tests/test_canvas.py.

Added `canvas_film` and the `canvas` subcommand. It skips an existing `story.canvas` with "exists", writes `story.generated.canvas` under `--force`, lints the vision prompt before any call, creates scenes, crops, cards and the canvas from each source photo, runs `check`, and exits 2 for missing sources or an empty scene reply.

- First `--full` run: 1 failed (`test_canvas_force_writes_generated_canvas`). The test had replaced `sources/`, which left the original `story.canvas` pointing at a deleted source photo, so `check` correctly failed. The test now keeps the film's real source photo, as the plan's Definition of done describes.
- `sdlc_stage.py verify --feature 002-vdlc-book-piece-2-canvas-from --phase 4 --full` → passed: whole suite 49 passed, and the Verify blocks of phases 1–4 all passed.

Deviations: `main()` puts `check` and `canvas` under one `try/except (FileNotFoundError, CanvasInputError)` and builds the error report in three statements (`Report.add` returns `None`). `canvas_film` also adds an `ok` report row per source and per scene. Not covered by tests: a live call to `qwen3-vl:235b-cloud`, which needs `OLLAMA_API_KEY` and runs in piece 7's workflow.
