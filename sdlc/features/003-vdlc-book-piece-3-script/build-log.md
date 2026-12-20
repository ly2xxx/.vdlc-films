# Build log: 003-vdlc-book-piece-3-script

## Phase 1: Script inputs, prompt, and reply validation

Status: passed. Files: vdlc/script.py, tests/test_script.py.

Added `vdlc/script.py` with the title and logline extractor, `dialogue_lines`, scene card resolution, `scene_prompt` (built from action, dialogue, cards and the previous panels, never the raw scene file), the static prompt lint, and `validate_panels` for counts, ids, narration, shot lint, card ids and the dialogue-bullet match.

- `sdlc_stage.py verify --feature 003-vdlc-book-piece-3-script --phase 1` → phase Verify passed (`python -m pytest tests/test_script.py -v`: 25 passed). Its scope line flagged only local `__pycache__` files, which were removed and are not committed.

Deviations: the prompt also lists the parsed Dialogue bullets, which helps the model copy them exactly. `validate_panels` checks types (narration, shot, characters, props, dialogue) before using them, and raises `ScriptValidationError` with a clear message when one is wrong.
