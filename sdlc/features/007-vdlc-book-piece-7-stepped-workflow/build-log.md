# Build log: 007-vdlc-book-piece-7-stepped-workflow

## Phase 1: Workflow skeleton, triggers, and resolve

Status: passed. Files changed: .github/workflows/vdlc-github-book.yml, tests/test_workflow.py.

Added the "VDLC Picture Book" workflow with Run workflow inputs (`film`, `start`, `force`), the `vdlc` issue trigger, write permissions, the shared secrets and model variables, and a `resolve` job that reads the film from the inputs or the issue's `film: <folder>` line and checks out or creates the branch `vdlc/<film>`. Structural tests load the YAML with PyYAML.

Commands:
- `python3 ../.github/actions/sdlc-stage/sdlc_stage.py verify --test-command 'python -m pytest -q' --feature 007-vdlc-book-piece-7-stepped-workflow --phase 1` → Result: PASSED (7 passed).

Deviations:
- `issues:` has `types: [opened, labeled]` instead of no filter, so editing, commenting on or closing a labelled issue does not start another paid run.
- Model variables fall back with `||` to `vdlc/config.py`'s defaults (`'40'` for `VDLC_MAX_IMAGES`). An unset Actions variable is an empty string, which `load_config` would use as the model name and `VDLC_MAX_IMAGES` would reject (exit 2). Added `test_variable_defaults_match_config` to keep the two in step.
- `resolve` also requires the film to match `^[A-Za-z0-9._-]+$` and `films/<film>` to exist on main. The film is pasted into later `run:` lines, so an issue body like `film: $(cmd)` must not get through.
- The issue body is passed through `tr -d '\r'` so a body typed in the browser (CRLF) still matches.
