# Build log: 017-vdlc-lint-piece-2-narration-lint

## Phase 1: Planning-note lint

Status: built. Files changed: `vdlc/lint.py`, `tests/test_lint.py`.

`vdlc/lint.py` gains `PLANNING_PHRASES` and `planning_notes(narration)`, which returns the phrases found (whole words, case-insensitive, in tuple order) and then `"quotation marks"` if the text has `"`, `“`, `”`, `「` or `」`. The blocklist functions are unchanged. Tests as the plan lists them; `tests/test_lint.py` now imports `pytest` for the parametrized tests.

Commands and results:
- `python -m pytest tests/test_lint.py -v`: 28 passed.
- `sdlc_stage.py verify … --phase 1`: Result PASSED, scope: 2 files, all inside the targets.

Deviations: none.
