# Build log: 012-vdlc-qc-piece-1-story-named

## Phase 1: Add book_slug

Status: done. Files changed: `vdlc/book.py`, `tests/test_book.py`.

Added `book_slug(title, fallback)` to `vdlc/book.py` exactly as the plan gives it (NFKD, ASCII only, lower case, runs of other characters to `-`, cut to 60, fallback when empty). Added the three plan tests; no output path changes yet.

Commands:
- `python -m pytest tests/test_book.py -v`: 37 passed.
- `sdlc_stage.py verify --test-command "python -m pytest -q" --feature 012-vdlc-qc-piece-1-story-named --phase 1`: exit 0.

Deviations: none.
