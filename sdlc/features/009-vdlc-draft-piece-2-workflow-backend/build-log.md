## Phase 1: Fix sketch-draft defects

Status: passed. Files: `vdlc/pictures.py`, `vdlc/book.py`, `tests/test_pictures.py`, `tests/test_book.py`.

An `OSError` from `_save_sketch_jpeg` (an unreadable sketch) now fails only that panel with issue "unreadable sketch for scene <id>" and the run carries on; `_manifest_backend` counts `existing` as `gemini`.

Commands: `python -m pytest tests/test_pictures.py tests/test_book.py -v` → 67 passed (phase check exit 0).

Deviations: the failed entry reuses `_failed_sketch_entry` and replaces its issue text; the report row is `fail` `panel <id>` with the same issue.

