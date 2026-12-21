# Build log: 011-vdlc-canvas-py-keep-the-vision

## Phase 1: Title node in build_canvas

**Status:** done. **Files changed:** `vdlc/canvas.py`, `tests/test_canvas.py`.

Added `reply_title_logline` and gave `build_canvas` keyword-only `title` and `logline`; it now prepends a `title` text node (`# <title>` then the logline), falling back to the film folder name and the scene titles joined with `"; "`. Existing scene, sketch and card nodes and edges are unchanged.

Commands and results:

- `python -m pytest tests/test_canvas.py -v` (the phase's Verify block): 25 passed.
- With the old `vdlc/canvas.py` and the new tests: collection error (`reply_title_logline` does not exist), so the new tests depend on the change.
- `sdlc_stage.py verify --test-command "python -m pytest -q" --feature 011-vdlc-canvas-py-keep-the-vision --phase 1`: exit 0; scope inside the targets, no frozen file touched, contract matches the tag.

Deviations from the plan: the tests share two small helpers, `_two_records` and `_two_paths`, for the records and card paths the plan lists, instead of repeating them in each test. The asserted values are the plan's.
