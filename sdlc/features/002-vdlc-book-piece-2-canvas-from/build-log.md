# Build log: 002-vdlc-book-piece-2-canvas-from

## Phase 1: Fix piece-1 gaps and test isolation

Status: passed. Files: vdlc/vault.py, vdlc/__main__.py, tests/conftest.py, tests/test_vault.py, tests/test_main.py.

`load_film` now raises `FileNotFoundError` for a missing film folder or `scenes/`, and `check` turns that into exit 2 with a failure row. `Card.negative_terms` also reads the first `> ` quote under `## Negative terms`. An autouse fixture clears `GITHUB_STEP_SUMMARY` for every test.

- `sdlc_stage.py verify --feature 002-vdlc-book-piece-2-canvas-from --phase 1` → passed (`python -m pytest tests/test_vault.py tests/test_main.py -v`: 22 passed).

Deviations: the plan wrote `Report("VDLC").add(...).emit()` as one chain, but `Report.add` returns `None` (piece 1), so the report is built in three statements with the same effect. The `real_summary` session fixture restores the previous `GITHUB_STEP_SUMMARY` value on teardown.
