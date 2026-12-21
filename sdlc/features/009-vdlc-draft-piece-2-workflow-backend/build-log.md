## Phase 1: Fix sketch-draft defects

Status: passed. Files: `vdlc/pictures.py`, `vdlc/book.py`, `tests/test_pictures.py`, `tests/test_book.py`.

An `OSError` from `_save_sketch_jpeg` (an unreadable sketch) now fails only that panel with issue "unreadable sketch for scene <id>" and the run carries on; `_manifest_backend` counts `existing` as `gemini`.

Commands: `python -m pytest tests/test_pictures.py tests/test_book.py -v` → 67 passed (phase check exit 0).

Deviations: the failed entry reuses `_failed_sketch_entry` and replaces its issue text; the report row is `fail` `panel <id>` with the same issue.

## Phase 2: Add workflow image-backend resolution

Status: passed. Files: `.github/workflows/vdlc-github-book.yml`, `tests/test_workflow.py`.

Added the `image_backend` Run-workflow input (auto, gemini, sketch; default auto) and a `backend` output on `resolve`. The resolve step reads an optional first `image_backend:` line from an issue body, resolves `auto` from `GEMINI_API_KEY`, fails for `gemini` without the key or an unknown value, and writes one "Image backend: ..." summary line.

Commands: `python -m pytest tests/test_workflow.py -v` → 35 passed (phase check exit 0); `actionlint 1.7.9` on the workflow → no findings.

Deviations: the step still reads the issue body with `jq` from `$GITHUB_EVENT_PATH` (an existing test pins `jq -r '.issue.body`), falling back to `ISSUE_BODY` when that is empty; the test helper therefore also writes an event file with the `vdlc` label and sets `GITHUB_EVENT_NAME`/`GITHUB_EVENT_PATH`, and runs from the repo root so `films/001-walter-dad` exists.

