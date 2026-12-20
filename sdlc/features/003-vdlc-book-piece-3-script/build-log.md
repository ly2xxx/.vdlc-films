# Build log: 003-vdlc-book-piece-3-script

## Phase 1: Script inputs, prompt, and reply validation

Status: passed. Files: vdlc/script.py, tests/test_script.py.

Added `vdlc/script.py` with the title and logline extractor, `dialogue_lines`, scene card resolution, `scene_prompt` (built from action, dialogue, cards and the previous panels, never the raw scene file), the static prompt lint, and `validate_panels` for counts, ids, narration, shot lint, card ids and the dialogue-bullet match.

- `sdlc_stage.py verify --feature 003-vdlc-book-piece-3-script --phase 1` → phase Verify passed (`python -m pytest tests/test_script.py -v`: 25 passed). Its scope line flagged only local `__pycache__` files, which were removed and are not committed.

Deviations: the prompt also lists the parsed Dialogue bullets, which helps the model copy them exactly. `validate_panels` checks types (narration, shot, characters, props, dialogue) before using them, and raises `ScriptValidationError` with a clear message when one is wrong.

## Phase 2: `script_film` generation and book outputs

Status: passed. Files: vdlc/script.py, tests/test_script.py.

Added `script_film`, which skips when both outputs exist (unless `force`), lints every prompt before any call, makes one `VDLC_TEXT_MODEL` call per scene with the previous panels, validates every reply and the 20-panel cap, and only then writes `book/script.json` and `book/script.md`. Also added `_render_markdown`.

- `sdlc_stage.py verify --feature 003-vdlc-book-piece-3-script --phase 2` → passed (`python -m pytest tests/test_script.py -v`: 46 passed).

Deviations: the test helper `_reply_for` always places a scene's Dialogue bullets in its panels (on panel 1, or spread when `spread=True`), not "empty dialogue by default". Film 001's scenes 1 and 4 have Dialogue bullets, so an empty-dialogue reply would correctly fail validation.

## Phase 3: CLI dispatch and regression

Status: passed. Files: vdlc/__main__.py, tests/test_script.py.

Added the `script` subcommand (`--force`) to the CLI. Missing film input exits 2 through the existing handler, a validation failure exits 1, and success writes both files and exits 0.

- `sdlc_stage.py verify --feature 003-vdlc-book-piece-3-script --phase 3 --full` → passed: whole suite 99 passed, and the Verify blocks of phases 1–3 all passed.

Deviations: none. Not covered by tests: a live `VDLC_TEXT_MODEL` call. That runs in piece 7's workflow.
