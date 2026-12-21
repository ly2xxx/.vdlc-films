# Build log: 012-vdlc-qc-piece-1-story-named

## Phase 1: Add book_slug

Status: done. Files changed: `vdlc/book.py`, `tests/test_book.py`.

Added `book_slug(title, fallback)` to `vdlc/book.py` exactly as the plan gives it (NFKD, ASCII only, lower case, runs of other characters to `-`, cut to 60, fallback when empty). Added the three plan tests; no output path changes yet.

Commands:
- `python -m pytest tests/test_book.py -v`: 37 passed.
- `sdlc_stage.py verify --test-command "python -m pytest -q" --feature 012-vdlc-qc-piece-1-story-named --phase 1`: exit 0.

Deviations: none.

## Phase 2: Story-named book and stale cleanup

Status: done. Files changed: `vdlc/book.py`, `tests/test_book.py`.

`book_film` now reads the script first, writes `book/<slug>.pdf`, adds `"pdf"` to `book.json`, skips only when the previous manifest's `pdf` equals the new name and that file exists, and afterwards deletes `book/book.pdf` and the previously named PDF when they differ from the new name. Tests that pinned `book/book.pdf` now go through `_outputs`, which derives the slug from `script.json`; the six new plan tests were added.

Commands:
- `python -m pytest tests/test_book.py -v`: 46 passed.
- `sdlc_stage.py verify --test-command "python -m pytest -q" --feature 012-vdlc-qc-piece-1-story-named --phase 2`: exit 0.

Deviations:
- The manifest read is a helper, `_previous_pdf_name(json_path)`, which also accepts only a plain `*.pdf` file name (no `/`, `..`). A hand-edited `book.json` naming `../x.pdf` would otherwise make the cleanup delete a file outside `book/`; the design's rules keep files inside the repo. Extra test: `test_manifest_pdf_outside_book_folder_is_never_deleted`.
- `_outputs` falls back to `<film name>.pdf` when `script.json` is missing or malformed, instead of raising: the bad-script tests call it to assert nothing was written.
- `test_skip_when_both_outputs_exist` now writes a valid book and a manifest naming `test-film.pdf` (the old version deleted `script.json`; the slug now needs the title). The row-lookup helper `_rows(report, item)` follows `_backend_rows`.
